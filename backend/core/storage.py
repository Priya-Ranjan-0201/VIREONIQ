"""Pluggable document storage backend (local disk for dev, S3/R2-compatible for production)."""

from __future__ import annotations

import os
import shutil
import socket
import struct
import time
import uuid
from abc import ABC, abstractmethod
from typing import Optional

from core.config import settings


class StorageBackend(ABC):
    """Abstract object storage interface for uploaded documents."""

    @abstractmethod
    def put_bytes(self, user_id: uuid.UUID, data: bytes) -> str:
        """Store raw bytes under a random UUID key (never using user-supplied filenames)."""

    @abstractmethod
    def delete_object(self, storage_key: str) -> None:
        """Delete a single stored object by key."""

    @abstractmethod
    def delete_user_prefix(self, user_id: uuid.UUID) -> None:
        """Delete all stored objects belonging to a user."""

    @abstractmethod
    def purge_older_than(self, max_age_seconds: int) -> int:
        """Delete objects older than max_age_seconds; returns number removed."""


class LocalDiskStorage(StorageBackend):
    """Local filesystem storage for development and offline testing."""

    def __init__(self, base_dir: Optional[str] = None) -> None:
        self.base_dir: str = base_dir or os.getenv("UPLOAD_DIR") or "uploads"
        os.makedirs(self.base_dir, exist_ok=True)

    def _resolve_safe_path(self, storage_key: str) -> str:
        clean_key = storage_key.lstrip("/\\").replace("..", "")
        full_path = os.path.abspath(os.path.join(self.base_dir, clean_key))
        base_abs = os.path.abspath(self.base_dir)
        if not full_path.startswith(base_abs + os.sep) and full_path != base_abs:
            raise ValueError("Invalid storage key path traversal attempt.")
        return full_path

    def put_bytes(self, user_id: uuid.UUID, data: bytes) -> str:
        storage_key = f"{user_id}/{uuid.uuid4()}"
        target = self._resolve_safe_path(storage_key)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(data)
        return storage_key

    def delete_object(self, storage_key: str) -> None:
        target = self._resolve_safe_path(storage_key)
        if os.path.isfile(target):
            os.remove(target)

    def delete_user_prefix(self, user_id: uuid.UUID) -> None:
        user_dir = self._resolve_safe_path(str(user_id))
        if os.path.isdir(user_dir):
            shutil.rmtree(user_dir, ignore_errors=True)

    def purge_older_than(self, max_age_seconds: int) -> int:
        cutoff = time.time() - max_age_seconds
        removed = 0
        for root, _, files in os.walk(self.base_dir):
            for fname in files:
                fpath = os.path.join(root, fname)
                try:
                    if os.path.getmtime(fpath) < cutoff:
                        os.remove(fpath)
                        removed += 1
                except OSError:
                    pass
        return removed


class S3Storage(StorageBackend):
    """S3 / Cloudflare R2-compatible encrypted object storage."""

    def __init__(self, bucket_name: str, region: Optional[str] = None, endpoint_url: Optional[str] = None) -> None:
        import boto3

        self.bucket_name = bucket_name
        self.client = boto3.client(
            "s3",
            region_name=region or os.getenv("AWS_REGION", "auto"),
            endpoint_url=endpoint_url or os.getenv("S3_ENDPOINT_URL") or None,
        )

    def put_bytes(self, user_id: uuid.UUID, data: bytes) -> str:
        storage_key = f"uploads/{user_id}/{uuid.uuid4()}"
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=storage_key,
            Body=data,
            ServerSideEncryption="AES256",
        )
        return storage_key

    def delete_object(self, storage_key: str) -> None:
        self.client.delete_object(Bucket=self.bucket_name, Key=storage_key)

    def delete_user_prefix(self, user_id: uuid.UUID) -> None:
        prefix = f"uploads/{user_id}/"
        resp = self.client.list_objects_v2(Bucket=self.bucket_name, Prefix=prefix)
        objs = [{"Key": item["Key"]} for item in resp.get("Contents", [])]
        if objs:
            self.client.delete_objects(Bucket=self.bucket_name, Delete={"Objects": objs})

    def purge_older_than(self, max_age_seconds: int) -> int:
        return 0


def get_storage_backend() -> StorageBackend:
    """Return S3Storage in production when S3_BUCKET_NAME is set, else LocalDiskStorage."""
    bucket = os.getenv("S3_BUCKET_NAME", "").strip()
    if settings.is_production and bucket:
        return S3Storage(bucket_name=bucket)
    return LocalDiskStorage()


def scan_bytes_for_malware(data: bytes) -> None:
    """
    Optional ClamAV INSTREAM malware scan hook.
    Fails closed when CLAMAV_REQUIRED=true and ClamAV is unreachable or reports FOUND.
    """
    clamav_host = os.getenv("CLAMAV_HOST", "").strip()
    clamav_required = os.getenv("CLAMAV_REQUIRED", "false").lower() == "true"
    if not clamav_host and not clamav_required:
        return

    host = clamav_host or "clamav"
    port = int(os.getenv("CLAMAV_PORT", "3310"))
    try:
        with socket.create_connection((host, port), timeout=5) as sock:
            sock.sendall(b"zINSTREAM\0")
            sock.sendall(struct.pack("!I", len(data)) + data)
            sock.sendall(struct.pack("!I", 0))
            response = sock.recv(1024).decode("utf-8", errors="ignore")
    except OSError as exc:
        if clamav_required or settings.is_production:
            raise RuntimeError(f"Malware scanner unavailable: {exc}") from exc
        return

    if "FOUND" in response:
        raise ValueError("Uploaded file failed malware scan.")
