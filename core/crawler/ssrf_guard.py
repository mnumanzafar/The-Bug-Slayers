"""
SSRF (Server-Side Request Forgery) & URL Security Guard (architecture.md §9.7, F-07, AI_RULES.md §7).
Blocks private, loopback, link-local, cloud-metadata, CGNAT, and reserved IPv4/IPv6 ranges
both before request dispatch and on every redirect hop.
"""
from __future__ import annotations

import ipaddress
import socket
from typing import Callable, List, Optional, Sequence
from urllib.parse import urljoin, urlparse

MAX_URL_LENGTH = 2048
ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata.google.internal",
    "metadata",
    "instance-data",
}
BLOCKED_HOSTNAME_SUFFIXES = (
    ".localhost",
    ".local",
    ".internal",
    ".home.arpa",
    ".intranet",
    ".corp",
    ".lan",
)

CGNAT_NETWORK = ipaddress.ip_network("100.64.0.0/10")
BENCHMARK_NETWORK = ipaddress.ip_network("198.18.0.0/15")


class SSRFViolationError(ValueError):
    """Raised when a URL or redirect target violates SSRF or URL security policies."""


def is_ip_address_blocked(ip_str: str) -> bool:
    """
    Return True if the IPv4 or IPv6 address is loopback, private, link-local (169.254.0.0/16),
    multicast, unspecified (0.0.0.0 / ::), reserved, CGNAT (100.64.0.0/10), or IPv4-mapped private.
    """
    try:
        addr = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return True

    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped

    if (
        addr.is_loopback
        or addr.is_private
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_unspecified
        or addr.is_reserved
    ):
        return True

    if isinstance(addr, ipaddress.IPv4Address):
        if addr in CGNAT_NETWORK or addr in BENCHMARK_NETWORK:
            return True
        if str(addr).startswith("0."):
            return True

    return False


def default_dns_resolver(hostname: str, port: int = 80) -> List[str]:
    """Resolve hostname via OS socket.getaddrinfo and return all resolved IP strings."""
    try:
        infos = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise SSRFViolationError(f"DNS resolution failed for host '{hostname}': {exc}") from exc

    ips: List[str] = []
    for info in infos:
        sockaddr = info[4]
        if sockaddr and len(sockaddr) >= 1:
            ip_val = str(sockaddr[0]).split("%")[0]
            if ip_val not in ips:
                ips.append(ip_val)
    if not ips:
        raise SSRFViolationError(f"DNS resolution returned no IP addresses for '{hostname}'")
    return ips


class SSRFGuard:
    """
    Stateful or stateless URL and redirect security validator.
    Accepts an optional custom dns_resolver for deterministic offline unit tests.
    """

    def __init__(
        self,
        enabled: bool = True,
        max_url_length: int = MAX_URL_LENGTH,
        max_redirects: int = 5,
        dns_resolver: Optional[Callable[[str, int], Sequence[str]]] = None,
    ) -> None:
        self.enabled = enabled
        self.max_url_length = max_url_length
        self.max_redirects = max_redirects
        self.dns_resolver = dns_resolver or default_dns_resolver

    def validate_url(self, raw_url: str, resolve_dns: bool = True) -> str:
        """
        Validate URL format, scheme, credentials, hostname, and resolved IP addresses.
        Returns normalized URL string or raises SSRFViolationError.
        """
        if not isinstance(raw_url, str) or not raw_url.strip():
            raise SSRFViolationError("URL cannot be empty.")

        cleaned = raw_url.strip()
        if len(cleaned) > self.max_url_length:
            raise SSRFViolationError(
                f"URL length ({len(cleaned)}) exceeds maximum allowed ({self.max_url_length})."
            )

        if any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
            raise SSRFViolationError("URL contains forbidden control characters.")

        parsed = urlparse(cleaned)
        scheme = (parsed.scheme or "").lower()
        if scheme not in ALLOWED_SCHEMES:
            raise SSRFViolationError(
                f"URL scheme '{scheme}' is not allowed; only http and https are permitted."
            )

        if parsed.username is not None or parsed.password is not None:
            raise SSRFViolationError("URLs containing embedded credentials are forbidden.")

        hostname = (parsed.hostname or "").strip().lower().rstrip(".")
        if not hostname:
            raise SSRFViolationError("URL must include a valid hostname.")

        if not self.enabled:
            return cleaned

        if hostname in BLOCKED_HOSTNAMES or hostname.endswith(BLOCKED_HOSTNAME_SUFFIXES):
            raise SSRFViolationError(
                f"Hostname '{hostname}' is blocked by SSRF security policy."
            )

        # Check if hostname is a literal IP address (including bracketed IPv6)
        try:
            ip_obj = ipaddress.ip_address(hostname)
            if is_ip_address_blocked(str(ip_obj)):
                raise SSRFViolationError(
                    f"Direct IP address '{hostname}' is in a blocked private/internal range."
                )
            return cleaned
        except ValueError as exc:
            if isinstance(exc, SSRFViolationError):
                raise

        if resolve_dns:
            port = parsed.port or (443 if scheme == "https" else 80)
            resolved_ips = self.dns_resolver(hostname, port)
            if not resolved_ips:
                raise SSRFViolationError(f"Host '{hostname}' resolved to zero IP addresses.")
            for ip_str in resolved_ips:
                if is_ip_address_blocked(ip_str):
                    raise SSRFViolationError(
                        f"Host '{hostname}' resolved to blocked internal/private IP '{ip_str}'."
                    )

        return cleaned

    def validate_redirect_hop(
        self,
        current_url: str,
        location_header: str,
        hop_index: int,
        resolve_dns: bool = True,
    ) -> str:
        """
        Resolve relative or absolute redirect Location header against current_url
        and re-validate the target against SSRF rules and redirect hop limits.
        """
        if hop_index > self.max_redirects:
            raise SSRFViolationError(
                f"Redirect chain exceeded maximum allowed hops ({self.max_redirects})."
            )
        if not location_header or not location_header.strip():
            raise SSRFViolationError("Redirect response is missing a valid Location header.")

        next_url = urljoin(current_url, location_header.strip())
        return self.validate_url(next_url, resolve_dns=resolve_dns)

