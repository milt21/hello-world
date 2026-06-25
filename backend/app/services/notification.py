"""
Sends expiry alert emails via SendGrid. Called by the scheduler service.
"""

import json
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, To
from app.core.config import settings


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

    body = EXPIRY_EMAIL_TEMPLATE.format(
        days=days,
        common_name=common_name,
        hostname=hostname,
        port=port,
        issuer=issuer or "Unknown",
        not_after=not_after,
        color=_days_color(days),
        dashboard_url=dashboard_url,
        cert_id=cert_id,
    )

    message = Mail(
        from_email=(settings.SENDGRID_FROM_EMAIL, settings.SENDGRID_FROM_NAME),
        to_emails=To(to_email, to_name),
        subject=f"[CertGuard] {common_name} expires in {days} days",
        html_content=body,
    )

    try:
        sg = SendGridAPIClient(settings.SENDGRID_API_KEY)
        response = sg.send(message)
        return response.status_code in (200, 202)
    except Exception:
        return False
