"""Server settings.

Numeric values here are *initial* values from the product spec (section 4).
They must be measured and validated in Phase 1; they are configurable on purpose.
Secrets come only from the environment and are never logged.
"""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DETECTOR_", env_file=".env", extra="ignore")

    env: str = "development"

    # Supabase (server-side only).
    supabase_url: str = ""
    supabase_service_role_key: SecretStr = SecretStr("")
    supabase_jwt_secret: SecretStr = SecretStr("")
    # Direct Postgres connection (server only). Empty = in-memory store (dev/tests).
    database_url: SecretStr = SecretStr("")

    # Error tracking. Personal content is scrubbed before sending (Phase 6).
    sentry_dsn: SecretStr = SecretStr("")

    # Fusion weights (initial: classifier 60%, statistics 30%, structure 10%).
    weight_classifier: float = 0.60
    weight_statistics: float = 0.30
    weight_structure: float = 0.10

    # Inconclusive band (initial: 40%-60%).
    inconclusive_low: float = 0.40
    inconclusive_high: float = 0.60

    # Input limits (initial).
    max_file_bytes: int = 25 * 1024 * 1024
    max_words: int = 25_000
    # Inputs above this word count run as background jobs (initial value).
    sync_max_words: int = 5_000

    # Data lifecycle. Raw text is deleted after this many days, no exceptions.
    raw_text_retention_days: int = Field(default=15, ge=1, le=15)

    # Entitlements (initial).
    trial_count: int = 2
    trial_length_days: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
