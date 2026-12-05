"""Server settings.

Numeric values here are *initial* values from the product spec (section 4).
They must be measured and validated in Phase 1; they are configurable on purpose.
Secrets come only from the environment and are never logged.
"""

import os
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DETECTOR_", env_file=".env", extra="ignore")

    env: str = "development"

    # Supabase (server-side only).
    # Falls back to SUPABASE_URL, which the Supabase integration for Vercel sets.
    supabase_url: str = os.environ.get("SUPABASE_URL", "")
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
    # Inputs above this word count run as background jobs (initial value). On serverless
    # hosts (Vercel) work after the response may be frozen, so every input runs inline;
    # the measured worst case (25,000 words) takes well under a second.
    sync_max_words: int = 25_000 if os.environ.get("VERCEL") else 5_000
    # Postgres pool size. Serverless instances each hold their own pool: keep it small.
    db_pool_max: int = 2 if os.environ.get("VERCEL") else 10

    # Data lifecycle. Raw text is deleted after this many days, no exceptions.
    raw_text_retention_days: int = Field(default=15, ge=1, le=15)

    # Store verification (server-only credentials; all optional until configured).
    store_sandbox: bool = True
    subscription_product_ids: list[str] = ["detector_monthly", "detector_yearly"]
    apple_issuer_id: str = ""
    apple_key_id: str = ""
    apple_bundle_id: str = "app.detector.detector"
    apple_private_key: SecretStr = SecretStr("")
    google_play_package_name: str = "app.detector.detector"
    google_play_service_account_json: SecretStr = SecretStr("")
    ms_tenant_id: str = ""
    ms_client_id: str = ""
    ms_client_secret: SecretStr = SecretStr("")

    # Entitlements (initial).
    trial_count: int = 2
    trial_length_days: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
