import re
import uuid
from datetime import datetime, date
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List

# Allows valid hostnames and bare IPv4 addresses. Rejects null bytes,
# whitespace, path traversal, and obviously malformed input before the
# scanner even attempts DNS resolution.
_HOSTNAME_RE = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)*"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$"
    r"|^(?:\d{1,3}\.){3}\d{1,3}$"
)


class CertificateScanRequest(BaseModel):
    hostname: str = Field(..., description="Domain or IP to scan", max_length=253)
    port: int = Field(443, ge=1, le=65535)

    @field_validator("hostname")
    @classmethod
    def validate_hostname(cls, v: str) -> str:
        v = v.strip().lower()
        if not _HOSTNAME_RE.match(v):
            raise ValueError("Invalid hostname format")
        return v


class CertificateCreate(BaseModel):
    hostname: str
    port: int = 443
    common_name: str
    issuer: Optional[str] = None
    not_before: Optional[date] = None
    not_after: Optional[date] = None
    source: str = "manual"


class CertificateUpdate(BaseModel):
    # hostname and port are intentionally excluded — changing them after
    # creation bypasses SSRF validation applied at scan time.
    is_monitored: Optional[bool] = None


class CertificateRead(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    common_name: str
    issuer: Optional[str]
    hostname: str
    port: int
    source: str
    not_before: Optional[date]
    not_after: Optional[date]
    days_until_expiry: Optional[int]
    status: str
    is_monitored: bool
    is_wildcard: bool
    is_self_signed: bool
    key_algorithm: Optional[str]
    key_size: Optional[int]
    fingerprint_sha256: Optional[str]
    last_checked_at: Optional[datetime]
    last_error: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CertificateStats(BaseModel):
    total: int
    valid: int
    expiring_soon: int  # <= 30 days
    expired: int
    error: int
