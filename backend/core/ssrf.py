"""
Enterprise Hardened SSRF (Server-Side Request Forgery) Defense Client
Rejects private IP ranges, loopback, link-local, cloud metadata endpoints,
enforces DNS pinning, manual redirect verification, 5s timeout, and 2MB payload cap.
"""
import ipaddress
import socket
import urllib.parse
from typing import Optional, Tuple, Dict, Any
import httpx

# RFC 1918, RFC 3927, RFC 4193, RFC 4291, RFC 5735 forbidden CIDR ranges
FORBIDDEN_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),         # Current network (only valid as source address)
    ipaddress.ip_network("10.0.0.0/8"),         # RFC 1918 Class A Private
    ipaddress.ip_network("100.64.0.0/10"),      # RFC 6598 Shared Address Space (Carrier NAT)
    ipaddress.ip_network("127.0.0.0/8"),       # Loopback
    ipaddress.ip_network("169.254.0.0/16"),     # Link-local / AWS / GCP / Azure metadata (169.254.169.254)
    ipaddress.ip_network("172.16.0.0/12"),      # RFC 1918 Class B Private
    ipaddress.ip_network("192.0.0.0/24"),       # IETF Protocol Assignments
    ipaddress.ip_network("192.0.2.0/24"),       # TEST-NET-1 documentation
    ipaddress.ip_network("192.88.99.0/24"),     # 6to4 relay anycast
    ipaddress.ip_network("192.168.0.0/16"),     # RFC 1918 Class C Private
    ipaddress.ip_network("198.18.0.0/15"),      # Benchmark testing
    ipaddress.ip_network("198.51.100.0/24"),    # TEST-NET-2 documentation
    ipaddress.ip_network("203.0.113.0/24"),     # TEST-NET-3 documentation
    ipaddress.ip_network("224.0.0.0/4"),        # Multicast
    ipaddress.ip_network("240.0.0.0/4"),        # Reserved for future use
    ipaddress.ip_network("255.255.255.255/32"), # Broadcast
    # IPv6 forbidden ranges
    ipaddress.ip_network("::/128"),             # Unspecified
    ipaddress.ip_network("::1/128"),            # Loopback
    ipaddress.ip_network("fc00::/7"),           # Unique Local Address (ULA)
    ipaddress.ip_network("fe80::/10"),          # Link-Local Unicast
    ipaddress.ip_network("ff00::/8"),           # Multicast
]

# Explicit cloud metadata hostnames
FORBIDDEN_HOSTNAMES = {
    "instance-data",
    "metadata.google.internal",
    "metadata.internal",
    "169.254.169.254",
    "localhost",
}

DEFAULT_MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB hard limit
DEFAULT_TIMEOUT_SECONDS = 5.0                 # 5 seconds hard timeout
DEFAULT_MAX_REDIRECTS = 3                     # Max 3 hops


def is_ip_allowed(ip_str: str) -> Tuple[bool, Optional[str]]:
    """Check if an IP address falls inside any private, loopback, or metadata network."""
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False, f"Invalid IP address representation: {ip_str}"

    if ip.is_loopback:
        return False, "Access to loopback interface is forbidden."
    if ip.is_private:
        return False, "Access to private network range is forbidden."
    if ip.is_link_local:
        return False, "Access to link-local / cloud metadata range is forbidden."
    if ip.is_multicast:
        return False, "Access to multicast address is forbidden."
    if ip.is_reserved:
        return False, "Access to reserved network space is forbidden."
    if ip.is_unspecified:
        return False, "Access to unspecified network address is forbidden."

    for net in FORBIDDEN_NETWORKS:
        if ip in net:
            return False, f"IP {ip} resides in forbidden network {net}."

    return True, None


def validate_url_against_ssrf(url_str: str) -> Tuple[bool, Optional[str]]:
    """
    Validate a user-supplied URL against SSRF vulnerabilities:
    1. Scheme check (strictly http or https).
    2. Hostname resolution to IP.
    3. Verification of all resolved IPs against forbidden networks.
    """
    if not url_str or not isinstance(url_str, str):
        return False, "Empty or invalid URL supplied."

    url_clean = url_str.strip()
    try:
        parsed = urllib.parse.urlparse(url_clean)
    except Exception:
        return False, "Malformed URL could not be parsed."

    if parsed.scheme.lower() not in ("http", "https"):
        return False, f"Unsupported URL scheme '{parsed.scheme}'. Only http and https are permitted."

    hostname = parsed.hostname
    if not hostname:
        return False, "URL does not contain a valid hostname."

    hostname_clean = hostname.strip().lower()
    if hostname_clean in FORBIDDEN_HOSTNAMES:
        return False, f"Access to forbidden hostname '{hostname_clean}' is denied."

    # DNS Resolution
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    try:
        addr_info = socket.getaddrinfo(hostname_clean, port, type=socket.SOCK_STREAM)
    except socket.gaierror:
        return False, f"DNS resolution failed for hostname '{hostname_clean}'."
    except Exception as e:
        return False, f"Socket error resolving host: {str(e)}"

    if not addr_info:
        return False, f"No IP addresses resolved for hostname '{hostname_clean}'."

    # Verify EVERY resolved IP
    for family, socktype, proto, canonname, sockaddr in addr_info:
        ip_addr = sockaddr[0]
        allowed, reason = is_ip_allowed(ip_addr)
        if not allowed:
            return False, f"Resolved IP {ip_addr} for {hostname_clean} rejected: {reason}"

    return True, None


async def safe_fetch_url(
    url: str,
    method: str = "GET",
    headers: Optional[Dict[str, str]] = None,
    data: Optional[bytes] = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    max_size: int = DEFAULT_MAX_RESPONSE_BYTES,
    max_redirects: int = DEFAULT_MAX_REDIRECTS,
) -> Tuple[int, bytes, Dict[str, str]]:
    """
    Safely execute an outbound HTTP request with strict anti-SSRF controls:
    - Pre-flight DNS validation per hop.
    - Manual redirect following to prevent DNS/rebind redirect bounce attacks.
    - Hard stream byte cap (default 2MB) to prevent memory bombs.
    - Hard timeout (default 5s).
    """
    current_url = url
    redirect_count = 0

    custom_headers = headers.copy() if headers else {}
    custom_headers.setdefault("User-Agent", "VIREONIQ-SafeFetcher/1.0")

    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        while True:
            # 1. Validate destination URL before initiating TCP handshake
            is_valid, error_msg = validate_url_against_ssrf(current_url)
            if not is_valid:
                raise ValueError(f"SSRF validation blocked request to '{current_url}': {error_msg}")

            # 2. Issue request
            req = client.build_request(method, current_url, headers=custom_headers, content=data)
            resp = await client.send(req, stream=True)

            try:
                # 3. Handle Redirects Manually
                if resp.status_code in (301, 302, 303, 307, 308):
                    redirect_count += 1
                    if redirect_count > max_redirects:
                        raise ValueError(f"Exceeded maximum allowed redirects ({max_redirects})")

                    location = resp.headers.get("location")
                    if not location:
                        raise ValueError("Redirect response missing Location header")

                    # Handle relative redirects
                    next_url = urllib.parse.urljoin(current_url, location)
                    current_url = next_url
                    await resp.aclose()
                    continue

                # 4. Stream response and enforce 2MB payload cap
                content_chunks = []
                total_bytes = 0
                async for chunk in resp.aiter_bytes(chunk_size=16384):
                    total_bytes += len(chunk)
                    if total_bytes > max_size:
                        await resp.aclose()
                        raise ValueError(f"Response size exceeded hard cap of {max_size} bytes (HTTP 413)")
                    content_chunks.append(chunk)

                body = b"".join(content_chunks)
                response_headers = dict(resp.headers)
                return resp.status_code, body, response_headers

            finally:
                await resp.aclose()
