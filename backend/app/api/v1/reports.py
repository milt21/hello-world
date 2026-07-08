import csv
import io
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.api.deps import get_current_user, require_admin
from app.models import User, Certificate, AuditLog
from app.schemas.certificate import CertificateStats

router = APIRouter()

# Characters that trigger formula execution in spreadsheet apps.
_FORMULA_CHARS = ("=", "+", "-", "@", "\t", "\r")


def _csv_safe(value: object) -> str:
    """Prefix values that start with formula trigger characters with a single quote.

    Prevents CSV injection when certificate fields from remote servers
    (common_name, issuer, hostname) are opened in Excel or Google Sheets.
    """
    s = "" if value is None else str(value)
    if s and s[0] in _FORMULA_CHARS:
        return "'" + s
    return s


@router.get("/summary")
async def summary_report(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Certificate).where(Certificate.organization_id == current_user.organization_id)
    )
    certs = result.scalars().all()

    buckets = {"0-7": [], "8-14": [], "15-30": [], "31-60": [], "61-90": [], "90+": [], "expired": []}
    for c in certs:
        if c.status == "expired":
            buckets["expired"].append(c)
        elif c.days_until_expiry is not None:
            d = c.days_until_expiry
            if d <= 7:
                buckets["0-7"].append(c)
            elif d <= 14:
                buckets["8-14"].append(c)
            elif d <= 30:
                buckets["15-30"].append(c)
            elif d <= 60:
                buckets["31-60"].append(c)
            elif d <= 90:
                buckets["61-90"].append(c)
            else:
                buckets["90+"].append(c)

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_certificates": len(certs),
        "expiry_buckets": {k: len(v) for k, v in buckets.items()},
        "critical": [
            {"id": str(c.id), "common_name": c.common_name, "days": c.days_until_expiry}
            for c in (buckets["expired"] + buckets["0-7"] + buckets["8-14"])
        ],
    }


@router.get("/export/csv")
async def export_csv(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Certificate)
        .where(Certificate.organization_id == current_user.organization_id)
        .order_by(Certificate.days_until_expiry.asc().nulls_last())
    )
    certs = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Common Name", "Hostname", "Port", "Issuer", "Not Before", "Not After",
        "Days Until Expiry", "Status", "Key Algorithm", "Key Size", "Is Wildcard",
        "Is Self-Signed", "Source", "Last Checked"
    ])
    for c in certs:
        writer.writerow([
            _csv_safe(c.common_name), _csv_safe(c.hostname), c.port,
            _csv_safe(c.issuer), c.not_before, c.not_after,
            c.days_until_expiry, c.status, c.key_algorithm, c.key_size,
            c.is_wildcard, c.is_self_signed, c.source,
            c.last_checked_at.isoformat() if c.last_checked_at else "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=certguard-export.csv"},
    )


@router.get("/audit")
async def audit_log(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=100, ge=1, le=500),
):
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.organization_id == current_user.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(l.id),
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
