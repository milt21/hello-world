"""
Connects to a host:port, retrieves the TLS certificate, and parses its metadata.
Uses asyncio + ssl for non-blocking I/O so we can scan hundreds of certs concurrently.
"""

import asyncio
import ssl
import socket
import json
from datetime import datetime, date, timezone
from typing import Optional
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.x509.oid import NameOID, ExtensionOID
import binascii

from app.core.config import settings


class ScanResult:
    def __init__(self):
        self.common_name: Optional[str] = None
        self.issuer: Optional[str] = None
        self.serial_number: Optional[str] = None
        self.fingerprint_sha256: Optional[str] = None
        self.not_before: Optional[date] = None
        self.not_after: Optional[date] = None
        self.days_until_expiry: Optional[int] = None
        self.subject_alt_names: list[str] = []
        self.key_algorithm: Optional[str] = None
        self.key_size: Optional[int] = None
        self.signature_algorithm: Optional[str] = None
        self.is_wildcard: bool = False
        self.is_self_signed: bool = False
        self.status: str = "valid"
        self.error: Optional[str] = None


async def scan_certificate(hostname: str, port: int = 443, timeout: int = None) -> ScanResult:
    timeout = timeout or settings.SCANNER_TIMEOUT_SECONDS
    result = ScanResult()

    try:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        loop = asyncio.get_event_loop()
        der_cert = await asyncio.wait_for(
            loop.run_in_executor(None, _fetch_cert_sync, hostname, port, ctx),
            timeout=timeout,
        )
        _parse_cert(der_cert, result)

        now = datetime.now(timezone.utc).date()
        if result.not_after:
            delta = (result.not_after - now).days
            result.days_until_expiry = delta
            if delta < 0:
                result.status = "expired"
            elif delta <= 30:
                result.status = "expiring_soon"
            else:
                result.status = "valid"
    except asyncio.TimeoutError:
        result.status = "error"
        result.error = f"Connection timed out after {timeout}s"
    except Exception as e:
        result.status = "error"
        result.error = str(e)

    return result


def _fetch_cert_sync(hostname: str, port: int, ctx: ssl.SSLContext) -> bytes:
    with socket.create_connection((hostname, port), timeout=10) as sock:
        with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
            return ssock.getpeercert(binary_form=True)


def _parse_cert(der_bytes: bytes, result: ScanResult) -> None:
    cert = x509.load_der_x509_certificate(der_bytes)

    try:
        result.common_name = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
    except (IndexError, Exception):
        result.common_name = "Unknown"

    try:
        issuer_cn = cert.issuer.get_attributes_for_oid(NameOID.COMMON_NAME)[0].value
        issuer_org = cert.issuer.get_attributes_for_oid(NameOID.ORGANIZATION_NAME)
        org = issuer_org[0].value if issuer_org else ""
        result.issuer = f"{issuer_cn} ({org})" if org else issuer_cn
    except Exception:
        result.issuer = "Unknown"

    result.serial_number = format(cert.serial_number, "x")
    result.fingerprint_sha256 = binascii.hexlify(cert.fingerprint(hashes.SHA256())).decode()

    result.not_before = cert.not_valid_before_utc.date()
    result.not_after = cert.not_valid_after_utc.date()

    try:
        san_ext = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME)
        result.subject_alt_names = [name.value for name in san_ext.value]
    except x509.ExtensionNotFound:
        result.subject_alt_names = []

    result.is_wildcard = result.common_name.startswith("*.")

    subject_bytes = cert.subject.public_bytes()
    issuer_bytes = cert.issuer.public_bytes()
    result.is_self_signed = subject_bytes == issuer_bytes

    pub_key = cert.public_key()
    key_type = type(pub_key).__name__
    if "RSA" in key_type:
        result.key_algorithm = "RSA"
        result.key_size = pub_key.key_size
    elif "EC" in key_type:
        result.key_algorithm = "EC"
        result.key_size = pub_key.key_size
    else:
        result.key_algorithm = key_type

    result.signature_algorithm = cert.signature_algorithm_oid.dotted_string


async def scan_many(targets: list[tuple[str, int]], concurrency: int = None) -> list[ScanResult]:
    concurrency = concurrency or settings.SCANNER_CONCURRENCY
    semaphore = asyncio.Semaphore(concurrency)

    async def bounded_scan(host: str, port: int) -> ScanResult:
        async with semaphore:
            return await scan_certificate(host, port)

    return await asyncio.gather(*[bounded_scan(h, p) for h, p in targets])
