"""Application settings, read from environment variables and the shared .env at the repo root."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
# One .env at the repo root is shared with the frontend (on Vercel the variables come from the project settings).
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Palawi CSR & Donor Management API"
    api_prefix: str = "/api/v1"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "palawi_csr"
    # Fill empty collections with the bundled seed data on startup.
    seed_on_startup: bool = True

    # Comma-separated list of origins allowed to call the API from a browser.
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Super Admin sign-in (head office registers). Leave the password empty to disable it.
    super_admin_email: str = "superadmin@palawi.org"
    super_admin_password: str | None = None
    # Signs session tokens. Optional: derived from the password when empty, so changing the
    # password also signs everyone out.
    auth_secret: str | None = None
    session_hours: int = 12

    # Integrations (not used by any endpoint yet; kept so the keys have a home).
    gemini_api_key: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_business_account_id: str | None = None
    whatsapp_access_token: str | None = None
    whatsapp_verify_token: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
