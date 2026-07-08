"""
Background scheduler: re-scans all monitored certificates daily and
fires expiry alerts when a certificate crosses a configured threshold.
"""

import asyncio
import functools
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models import Certificate, CertificateAlert, User, Organization
from app.services.certificate_scanner import scan_certificate
from app.services.notification import send_expiry_alert
from app.core.config import settings

logger = logging.getLogger(__name__)
scheduler = AsyncIOScheduler(timezone="UTC")


@scheduler.scheduled_job("cron", hour=2, minute=0)  # 02:00 UTC daily
async def daily_scan_all():
    logger.info("Starting daily certificate scan")
    async with AsyncSessionLocal() as db:
        stmt = select(Certificate).where(Certificate.is_monitored == True)
        result = await db.execute(stmt)
        certs = result.scalars().all()

        for cert in certs:
            try:
                scan = await scan_certificate(cert.hostname, cert.port)
                await db.execute(
                    update(Certificate)
                    .where(Certificate.id == cert.id)
                    .values(
                        common_name=scan.common_name or cert.common_name,
                        issuer=scan.issuer,
                        not_before=scan.not_before,
                        not_after=scan.not_after,
                        days_until_expiry=scan.days_until_expiry,
                        status=scan.status,
                        fingerprint_sha256=scan.fingerprint_sha256,
                        key_algorithm=scan.key_algorithm,
                        key_size=scan.key_size,
                        last_checked_at=datetime.now(timezone.utc),
                        last_error=scan.error,
                    )
                )
                await db.commit()

                if scan.not_after and scan.days_until_expiry is not None:
                    await _check_and_send_alerts(db, cert, scan.days_until_expiry)
            except Exception as e:
                logger.error("Error scanning cert %s: %s", cert.id, e)
                await db.rollback()

    logger.info("Daily scan complete — %d certificates checked", len(certs))


async def _check_and_send_alerts(db: AsyncSession, cert: Certificate, days: int) -> None:
    loop = asyncio.get_event_loop()

    # Iterate thresholds ascending so the most urgent (smallest) fires first.
    # If we iterated descending (90→1) a cert with 5 days remaining would consume
    # the "90-day" slot and never reach the "7-day" or "1-day" urgent alerts.
    for threshold in sorted(settings.alert_threshold_days):
        if days > threshold:
            continue

        existing = await db.execute(
            select(CertificateAlert).where(
                CertificateAlert.certificate_id == cert.id,
                CertificateAlert.threshold_days == threshold,
            )
        )
        if existing.scalar_one_or_none():
            continue

        org = await db.get(Organization, cert.organization_id)
        if not org:
            continue

        users_result = await db.execute(
            select(User).where(User.organization_id == cert.organization_id, User.is_active == True)
        )
        users = users_result.scalars().all()

        # Run the synchronous SendGrid HTTP call in a thread-pool executor so
        # it does not block the asyncio event loop during the email round-trip.
        any_sent = False
        for user in users:
            sent = await loop.run_in_executor(
                None,
                functools.partial(
                    send_expiry_alert,
                    to_email=user.email,
                    to_name=user.full_name or user.email,
                    cert_id=str(cert.id),
                    common_name=cert.common_name,
                    hostname=cert.hostname,
                    port=cert.port,
                    issuer=cert.issuer or "Unknown",
                    not_after=str(cert.not_after),
                    days=days,
                ),
            )
            if sent:
                any_sent = True

        # Only record the deduplication row when at least one delivery succeeded.
        # If every send failed, the row is NOT written so tomorrow's run retries.
        if any_sent:
            alert = CertificateAlert(
                certificate_id=cert.id,
                threshold_days=threshold,
                channel="email",
            )
            db.add(alert)
            await db.commit()
            logger.info("Alert sent: cert=%s threshold=%d days=%d", cert.id, threshold, days)
        else:
            logger.warning(
                "All alert deliveries failed for cert=%s threshold=%d", cert.id, threshold
            )
        break  # Only alert for the most urgent threshold per run
