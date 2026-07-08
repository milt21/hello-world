import uuid
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone

from app.database import get_db
from app.api.deps import get_current_user
from app.models import User, Certificate
from app.schemas.certificate import (
    CertificateRead,
    CertificateUpdate,
    CertificateScanRequest,
    CertificateStats,
)
from app.services.certificate_scanner import scan_certificate
from app.services.audit import create_audit_log

router = APIRouter()


async def _org_cert_count(db: AsyncSession, org_id: uuid.UUID) -> int:
    result = await db.execute(
        select(func.count()).where(Certificate.organization_id == org_id)
    )
    return result.scalar_one()


@router.get("", response_model=list[CertificateRead])
async def list_certificates(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Certificate)
        .where(Certificate.organization_id == current_user.organization_id)
        .order_by(Certificate.days_until_expiry.asc().nulls_last())
    )
    return result.scalars().all()


@router.get("/stats", response_model=CertificateStats)
async def certificate_stats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org_id = current_user.organization_id

    async def count(status_val=None, max_days=None):
        stmt = select(func.count()).where(Certificate.organization_id == org_id)
        if status_val:
            stmt = stmt.where(Certificate.status == status_val)
        if max_days is not None:
            stmt = stmt.where(Certificate.days_until_expiry <= max_days)
        return (await db.execute(stmt)).scalar_one()

    total = await count()
    valid = await count("valid")
    expiring = await count("expiring_soon")
    expired = await count("expired")
    error = await count("error")

    return CertificateStats(total=total, valid=valid, expiring_soon=expiring, expired=expired, error=error)


@router.post("/scan", response_model=CertificateRead, status_code=status.HTTP_201_CREATED)
async def scan_and_add(
    payload: CertificateScanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.models import Organization
    org = await db.get(Organization, current_user.organization_id)
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    count = await _org_cert_count(db, org.id)
    if count >= org.cert_limit:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Certificate limit ({org.cert_limit}) reached. Upgrade your plan.",
        )

    existing = await db.execute(
        select(Certificate).where(
            Certificate.organization_id == org.id,
            Certificate.hostname == payload.hostname,
            Certificate.port == payload.port,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Certificate for this hostname:port already exists")

    scan = await scan_certificate(payload.hostname, payload.port)

    cert = Certificate(
        organization_id=org.id,
        common_name=scan.common_name or payload.hostname,
        issuer=scan.issuer,
        serial_number=scan.serial_number,
        fingerprint_sha256=scan.fingerprint_sha256,
        hostname=payload.hostname,
        port=payload.port,
        source="scan",
        not_before=scan.not_before,
        not_after=scan.not_after,
        days_until_expiry=scan.days_until_expiry,
        status=scan.status,
        key_algorithm=scan.key_algorithm,
        key_size=scan.key_size,
        signature_algorithm=scan.signature_algorithm,
        is_wildcard=scan.is_wildcard,
        is_self_signed=scan.is_self_signed,
        last_checked_at=datetime.now(timezone.utc),
        last_error=scan.error,
    )
    db.add(cert)
    await db.flush()
    await create_audit_log(db, org.id, current_user.id, "scan", "certificate", str(cert.id), {"hostname": payload.hostname, "port": payload.port})
    await db.commit()
    await db.refresh(cert)
    return cert


@router.get("/{cert_id}", response_model=CertificateRead)
async def get_certificate(
    cert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cert = await db.get(Certificate, cert_id)
    if not cert or cert.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="Certificate not found")
    return cert


@router.patch("/{cert_id}", response_model=CertificateRead)
async def update_certificate(
    cert_id: uuid.UUID,
    payload: CertificateUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cert = await db.get(Certificate, cert_id)
    if not cert or cert.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="Certificate not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(cert, field, value)
    await db.commit()
    await db.refresh(cert)
    return cert


@router.post("/{cert_id}/rescan", response_model=CertificateRead)
async def rescan_certificate(
    cert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cert = await db.get(Certificate, cert_id)
    if not cert or cert.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="Certificate not found")

    scan = await scan_certificate(cert.hostname, cert.port)
    cert.common_name = scan.common_name or cert.common_name
    cert.issuer = scan.issuer
    cert.not_before = scan.not_before
    cert.not_after = scan.not_after
    cert.days_until_expiry = scan.days_until_expiry
    cert.status = scan.status
    cert.fingerprint_sha256 = scan.fingerprint_sha256
    cert.key_algorithm = scan.key_algorithm
    cert.key_size = scan.key_size
    cert.last_checked_at = datetime.now(timezone.utc)
    cert.last_error = scan.error

    await db.commit()
    await db.refresh(cert)
    return cert


@router.delete("/{cert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_certificate(
    cert_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cert = await db.get(Certificate, cert_id)
    if not cert or cert.organization_id != current_user.organization_id:
        raise HTTPException(status_code=404, detail="Certificate not found")
    await create_audit_log(db, current_user.organization_id, current_user.id, "delete", "certificate", str(cert_id), {"hostname": cert.hostname})
    await db.delete(cert)
    await db.commit()
