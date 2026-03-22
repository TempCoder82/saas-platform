import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Settings:
    # Database
    database_url: str = field(
        default_factory=lambda: os.environ["DATABASE_URL"]
    )

    # JWT
    jwt_secret: str = field(
        default_factory=lambda: os.environ["JWT_SECRET"]
    )
    jwt_algorithm: str = field(
        default_factory=lambda: os.environ.get("JWT_ALGORITHM", "HS256")
    )
    jwt_expiry_hours: int = field(
        default_factory=lambda: int(os.environ.get("JWT_EXPIRY_HOURS", "24"))
    )

    # Email
    smtp_host: str = field(
        default_factory=lambda: os.environ["SMTP_HOST"]
    )
    smtp_port: int = field(
        default_factory=lambda: int(os.environ.get("SMTP_PORT", "587"))
    )
    smtp_user: str = field(
        default_factory=lambda: os.environ["SMTP_USER"]
    )
    smtp_password: str = field(
        default_factory=lambda: os.environ["SMTP_PASSWORD"]
    )
    email_from: str = field(
        default_factory=lambda: os.environ.get("EMAIL_FROM", "noreply@example.com")
    )

    # Billing
    stripe_secret_key: str = field(
        default_factory=lambda: os.environ["STRIPE_SECRET_KEY"]
    )
    stripe_webhook_secret: str = field(
        default_factory=lambda: os.environ["STRIPE_WEBHOOK_SECRET"]
    )

    # App
    app_name: str = field(
        default_factory=lambda: os.environ.get("APP_NAME", "SaaS Platform")
    )
    app_env: str = field(
        default_factory=lambda: os.environ.get("APP_ENV", "development")
    )
    debug: bool = field(
        default_factory=lambda: os.environ.get("DEBUG", "false").lower() == "true"
    )
    allowed_origins: list = field(
        default_factory=lambda: os.environ.get(
            "ALLOWED_ORIGINS", "http://localhost:3000"
        ).split(",")
    )

    # Invitation
    invitation_expiry_hours: int = field(
        default_factory=lambda: int(os.environ.get("INVITATION_EXPIRY_HOURS", "72"))
    )


def _load_settings() -> Settings:
    try:
        return Settings()
    except KeyError as exc:
        raise RuntimeError(
            f"Missing required environment variable: {exc}"
        ) from exc


settings = _load_settings()
