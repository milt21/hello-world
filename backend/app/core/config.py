from pydantic_settings import BaseSettings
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

    SENDGRID_API_KEY: str
    SENDGRID_FROM_EMAIL: str = "alerts@certguard.io"
    SENDGRID_FROM_NAME: str = "CertGuard"

    SCANNER_TIMEOUT_SECONDS: int = 10
    SCANNER_CONCURRENCY: int = 20

    ALERT_THRESHOLDS: str = "90,60,30,14,7,1"

    @property
    def alert_threshold_days(self) -> List[int]:
        return [int(d) for d in self.ALERT_THRESHOLDS.split(",")]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
