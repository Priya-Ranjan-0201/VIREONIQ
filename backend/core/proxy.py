"""
Trusted Proxy & Client IP Identification
Safely extracts client IP from reverse proxies (Cloudflare, Nginx, Docker)
without allowing IP spoofing by untrusted peers.
"""
import ipaddress
from typing import Set
from fastapi import Request

DEFAULT_TRUSTED_PROXIES: Set[str] = {
    "127.0.0.1",
    "::1",
    "localhost",
    "testclient",
}

DOCKER_NETWORKS = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
]


def is_ip_trusted_proxy(ip_str: str) -> bool:
    """Checks whether the direct peer socket originates from a trusted internal proxy or container network."""
    if not ip_str:
        return False
    if ip_str in DEFAULT_TRUSTED_PROXIES:
        return True
    try:
        ip = ipaddress.ip_address(ip_str)
        return any(ip in net for net in DOCKER_NETWORKS)
    except ValueError:
        return False


def get_trusted_client_ip(request: Request) -> str:
    """
    Extracts verified client IP. Only trusts CF-Connecting-IP, X-Forwarded-For, or X-Real-IP
    if the direct socket peer (request.client.host) is a recognized trusted proxy.
    Otherwise, returns the raw request.client.host directly to prevent spoofing.
    """
    peer_ip = request.client.host if request.client else "127.0.0.1"

    if not is_ip_trusted_proxy(peer_ip):
        return peer_ip

    cf_connecting_ip = request.headers.get("cf-connecting-ip")
    if cf_connecting_ip:
        try:
            ipaddress.ip_address(cf_connecting_ip.strip())
            return cf_connecting_ip.strip()
        except ValueError:
            pass

    xff = request.headers.get("x-forwarded-for")
    if xff:
        ips = [ip.strip() for ip in xff.split(",") if ip.strip()]
        for ip in ips:
            try:
                ip_obj = ipaddress.ip_address(ip)
                if not any(ip_obj in net for net in DOCKER_NETWORKS):
                    return ip
            except ValueError:
                continue
        if ips:
            return ips[0]

    x_real_ip = request.headers.get("x-real-ip")
    if x_real_ip:
        try:
            ipaddress.ip_address(x_real_ip.strip())
            return x_real_ip.strip()
        except ValueError:
            pass

    return peer_ip
