"""constraints and indexes

Revision ID: 0002
Revises: 0001
Create Date: 2024-01-02 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Prevent duplicate alert emails from concurrent scheduler runs.
    op.create_unique_constraint(
        "uq_certificate_alerts_cert_threshold",
        "certificate_alerts",
        ["certificate_id", "threshold_days"],
    )

    # Prevent duplicate certificate entries per org.
    op.create_unique_constraint(
        "uq_certificates_org_host_port",
        "certificates",
        ["organization_id", "hostname", "port"],
    )

    # Index for fast Stripe webhook lookups (previously a full table scan).
    op.create_index(
        "ix_organizations_stripe_customer_id",
        "organizations",
        ["stripe_customer_id"],
        unique=False,
    )

    # Partial index for the nightly monitoring scan query.
    op.create_index(
        "ix_certificates_org_monitored",
        "certificates",
        ["organization_id"],
        postgresql_where=sa.text("is_monitored = TRUE"),
    )


def downgrade() -> None:
    op.drop_index("ix_certificates_org_monitored", table_name="certificates")
    op.drop_index("ix_organizations_stripe_customer_id", table_name="organizations")
    op.drop_constraint("uq_certificates_org_host_port", "certificates", type_="unique")
    op.drop_constraint("uq_certificate_alerts_cert_threshold", "certificate_alerts", type_="unique")
