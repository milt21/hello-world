from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    APP_NAME: str = "CertGuard"
    APP_ENV: str = "development"
    SECRET_KEY: str
    DEBUG: bool = False

    DATABASE_URL: str
    DATABASE_URL_SYNC: str

    AUTH0_DOMAIN: str
    AUTH0_API_AUDIENCE: str
    AUTH0_ALGORITHMS: List[str] = ["RS256"]

    STRIPE_SECRET_KEY: str
    STRIPE_WEBHOOK_SECRET: str
    STRIPE_PRICE_STARTER: str = ""
    STRIPE_PRICE_PROFESSIONAL: str = ""
    STRIPE_PRICE_BUSINESS: str = ""
    STRIPE_PRICE_ENTERPRISE: str = ""

    SENDGRID_API_KEY: str = ""
    SENDGRID_FROM_EMAIL: str = "alerts@certguard.io"
    SENDGRID_FROM_NAME: str = "CertGuard"

    SCANNER_TIMEOUT_SECONDS: int = 10
    SCANNER_CONCURRENCY: int = 20

    ALERT_THRESHOLDS: str = "90,60,30,14,7,1"

    # Comma-separated IPs allowed to scrape /metrics (Prometheus scraper only).
    # Do not include Docker bridge or proxy IPs — use a separate internal port instead.
    METRICS_ALLOWED_IPS: str = "127.0.0.1,::1"

    @field_validator("SENDGRID_API_KEY")
    @classmethod
    def sendgrid_key_format(cls, v: str) -> str:
        if v and not v.startswith("SG."):
            raise ValueError("SENDGRID_API_KEY must start with 'SG.'")
        return v

    @field_validator("ALERT_THRESHOLDS")
    @classmethod
    def parse_alert_thresholds(cls, v: str) -> str:
        try:
            parsed = [int(d.strip()) for d in v.split(",") if d.strip()]
        except ValueError:
            raise ValueError("ALERT_THRESHOLDS must be a comma-separated list of integers")
        if not parsed:
            raise ValueError("ALERT_THRESHOLDS must contain at least one value")
        if any(d <= 0 for d in parsed):
            raise ValueError("All ALERT_THRESHOLDS values must be positive integers")
        return v

    @property
    def alert_threshold_days(self) -> List[int]:
        return [int(d.strip()) for d in self.ALERT_THRESHOLDS.split(",") if d.strip()]

    @property
    def metrics_allowed_ips(self) -> set:
        return {ip.strip() for ip in self.METRICS_ALLOWED_IPS.split(",") if ip.strip()}

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
