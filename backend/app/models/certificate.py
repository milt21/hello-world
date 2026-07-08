import uuid
from datetime import datetime, date
from sqlalchemy import String, DateTime, Boolean, ForeignKey, Date, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Certificate(Base):
    __tablename__ = "certificates"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)

    # Identity
    common_name: Mapped[str] = mapped_column(String(255), nullable=False)
    subject_alt_names: Mapped[str | None] = mapped_column(Text)  # JSON array stored as text
    issuer: Mapped[str | None] = mapped_column(String(500))
    serial_number: Mapped[str | None] = mapped_column(String(255))
    fingerprint_sha256: Mapped[str | None] = mapped_column(String(64), index=True)

    # Discovery
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=443)
    source: Mapped[str] = mapped_column(String(50), default="scan")  # scan, azure, aws, manual

    # Validity
    not_before: Mapped[date | None] = mapped_column(Date)
    not_after: Mapped[date | None] = mapped_column(Date)
    days_until_expiry: Mapped[int | None] = mapped_column(Integer)

    # Status
    status: Mapped[str] = mapped_column(String(50), default="valid")  # valid, expiring_soon, expired, error
    is_monitored: Mapped[bool] = mapped_column(Boolean, default=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)

    # Metadata
    key_algorithm: Mapped[str | None] = mapped_column(String(50))
    key_size: Mapped[int | None] = mapped_column(Integer)
    signature_algorithm: Mapped[str | None] = mapped_column(String(100))
    is_wildcard: Mapped[bool] = mapped_column(Boolean, default=False)
    is_self_signed: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="certificates")
    alerts: Mapped[list["CertificateAlert"]] = relationship(back_populates="certificate", cascade="all, delete-orphan")


class CertificateAlert(Base):
    __tablename__ = "certificate_alerts"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    certificate_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("certificates.id"), nullable=False, index=True)
    threshold_days: Mapped[int] = mapped_column(Integer, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    channel: Mapped[str] = mapped_column(String(50), default="email")  # email, slack, teams

    certificate: Mapped["Certificate"] = relationship(back_populates="alerts")
