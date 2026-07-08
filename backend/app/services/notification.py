"""
Sends expiry alert emails via SendGrid. Called by the scheduler service.
"""

import html
import logging
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To
from app.core.config import settings

logger = logging.getLogger(__name__)


EXPIRY_EMAIL_TEMPLATE = """
<h2 style="color: #d97706;">⚠️ Certificate Expiry Alert — {days} days remaining</h2>
<p>This is an automated alert from <strong>CertGuard</strong>.</p>

<table style="border-collapse: collapse; width: 100%;">
  <tr><td style="padding: 8px; font-weight: bold;">Domain</td><td style="padding: 8px;">{common_name}</td></tr>
  <tr><td style="padding: 8px; font-weight: bold;">Hostname</td><td style="padding: 8px;">{hostname}:{port}</td></tr>
  <tr><td style="padding: 8px; font-weight: bold;">Issuer</td><td style="padding: 8px;">{issuer}</td></tr>
  <tr><td style="padding: 8px; font-weight: bold;">Expires</td><td style="padding: 8px;">{not_after}</td></tr>
  <tr><td style="padding: 8px; font-weight: bold;">Days Remaining</td><td style="padding: 8px; color: {color};">{days}</td></tr>
</table>

<p><a href="{dashboard_url}/certificates/{cert_id}" style="
  background: #2563eb; color: white; padding: 10px 20px;
  text-decoration: none; border-radius: 4px; display: inline-block; margin-top: 16px;
">View Certificate →</a></p>

<p style="color: #6b7280; font-size: 12px; margin-top: 24px;">
  You're receiving this because your organization monitors this certificate in CertGuard.
  <a href="{dashboard_url}/settings/notifications">Manage alerts</a>
</p>
"""


def _days_color(days: int) -> str:
    if days <= 7:
        return "#dc2626"
    if days <= 14:
        return "#ea580c"
    if days <= 30:
        return "#d97706"
    return "#16a34a"


def send_expiry_alert(
    to_email: str,
    to_name: str,
    cert_id: str,
    common_name: str,
    hostname: str,
    port: int,
    issuer: str,
    not_after: str,
    days: int,
    dashboard_url: str = "https://app.certguard.io",
) -> bool:
    if not settings.SENDGRID_API_KEY:
        return False

    # Strip CRLF before using cert fields in the email subject to prevent
    # SMTP header injection. These characters would let an attacker inject
    # additional headers (Bcc, Content-Type, etc.) into the outbound message.
    safe_subject_cn = common_name.replace("\r", "").replace("\n", "")

    # HTML-escape all certificate-derived fields before inserting them into the
    # email body. TLS certificate fields (CN, O, issuer) are attacker-controlled
    # and can contain arbitrary strings including HTML tags and script elements.
    body = EXPIRY_EMAIL_TEMPLATE.format(
        days=days,
        common_name=html.escape(common_name),
        hostname=html.escape(hostname),
        port=port,
        issuer=html.escape(issuer or "Unknown"),
        not_after=html.escape(str(not_after)),
        color=_days_color(days),
        dashboard_url=dashboard_url,
        cert_id=cert_id,
    )

    message = Mail(
        from_email=(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
        to_emails=To(to_email, to_name),
        subject=f"[CertGuard] {safe_subject_cn} expires in {days} days",
        html_content=body,
    )

    try:
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        return response.status_code in (200, 202)
    except Exception:
        logger.error("Failed to send expiry alert to %s for cert %s", to_email, cert_id, exc_info=True)
        return False
