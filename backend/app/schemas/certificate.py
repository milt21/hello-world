import uuid
from datetime import datetime, date
from pydantic import BaseModel, Field
from typing import Optional, List


class CertificateScanRequest(BaseModel):
    hostname: str = Field(..., description="Domain or IP to scan")
    port: int = Field(443, ge=1, le=65535)


class CertificateCreate(BaseModel):
    hostname: str
    port: int = 443
    common_name: str
    issuer: Optional[str] = None
    not_before: Optional[date] = None
    not_after: Optional[date] = None
    source: str = "manual"


class CertificateUpdate(BaseModel):
    is_monitored: Optional[bool] = None
    hostname: Optional[str] = None
    port: Optional[int] = None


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
