from functools import lru_cache
from typing import Literal
from pathlib import Path

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parents[1]  # apps/api -> apps -> repo root


class Settings(BaseSettings):
    app_name: str = "Grasp API"
    environment: str = "development"
    # Pooled Neon URL (PgBouncer) for application traffic.
    database_url: str = "postgresql+psycopg://grasp@localhost:5432/grasp"  # no password: set DATABASE_URL in .env
    # Direct (non-pooled) Neon URL for migrations; falls back to database_url.
    database_url_unpooled: str | None = None
    # Comma-separated list of allowed browser origins.
    frontend_url: str = "http://localhost:3000"
    # Clerk Frontend API URL, e.g. https://<instance>.clerk.accounts.dev. Tokens must carry this `iss`.
    clerk_issuer: str | None = None
    # Needed only to delete accounts (app.core.identity). Keep it in a git-ignored .env.
    clerk_secret_key: SecretStr | None = None
    # Real deletion of accounts unused for 12 months. Off until the owner switches it on in production.
    retention_delete_enabled: bool = False

    # Optional isolated Lean service (services/lean). Unset = no kernel checks; the exact verifier is used alone.
    lean_service_url: str | None = None
    lean_timeout_s: float = 90.0

    # Per-user request limits (in-process; see app/core/ratelimit.py). Set RATE_LIMIT_ENABLED=false to turn off.
    rate_limit_enabled: bool = True
    rate_limit_steps_per_minute: int = 40
    rate_limit_finish_per_minute: int = 20
    rate_limit_diagnosis_per_minute: int = 30
    # How a student's words about a step are read. "grammar" is only benchmarked on synthetic data so far.
    interpreter: Literal["patterns", "grammar"] = "patterns"
    rate_limit_attempts_per_hour: int = 30
    rate_limit_practice_per_minute: int = 60
    max_request_body_bytes: int = 16_384

    # Later files win: the repo-root .env is written by `neon env pull` / `neon deploy`,
    # so Neon-managed vars there override backend/.env. Real env vars beat both.
    model_config = SettingsConfigDict(
        env_file=(BACKEND_DIR / ".env", REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("database_url", "database_url_unpooled")
    @classmethod
    def use_psycopg_driver(cls, value: str | None) -> str | None:
        # Managed providers (Render, Neon, Supabase) hand out postgres:// URLs.
        if value is None:
            return None
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @property
    def migration_database_url(self) -> str:
        return self.database_url_unpooled or self.database_url

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.frontend_url.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
