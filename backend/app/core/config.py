"""Application settings. Everything environment-specific comes from env vars / .env."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "TalentPilot AI"
    environment: str = "development"  # development | test | production
    app_version: str = "1.0.0"  # reported to Sentry as the release
    debug: bool = False

    # Required. No credentials live in code: set DATABASE_URL in backend/.env (see .env.example).
    database_url: str = ""
    redis_url: str = "redis://127.0.0.1:63891/0"

    # Security. Empty outside production => a random per-process secret (sessions reset on restart); see get_settings.
    jwt_secret: str = Field(default="")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 30
    refresh_token_days: int = 14
    # Fernet key (urlsafe base64, 32 bytes) for encrypting OAuth tokens at rest.
    encryption_key: str = ""
    cors_origins: str = "http://localhost:3491,http://127.0.0.1:3491"
    rate_limit_per_minute: int = 120  # per authenticated user (or per IP when anonymous)
    rate_limit_per_ip_minute: int = 1000  # ceiling across all users sharing one IP
    auth_rate_limit_per_minute: int = 10

    # Database pool. Each API process holds up to (pool_size + max_overflow)
    # connections, so keep WEB_CONCURRENCY x (pool_size + max_overflow), plus the
    # worker, under Postgres max_connections (100 by default).
    db_pool_size: int = 10
    db_max_overflow: int = 20

    # Error monitoring. Unset -> Sentry stays off and nothing is sent anywhere.
    sentry_dsn: str = ""
    sentry_traces_sample_rate: float = 0.0  # 0 = errors only; raise for performance tracing

    # Storage
    storage_dir: str = str(Path(__file__).resolve().parents[2] / "storage")
    max_upload_mb: int = 8
    # Optional ClamAV daemon for malware scanning (host:port). Empty = built-in structural checks only.
    clamav_address: str = ""

    # LLM. Provider "anthropic" (Claude; empty key => deterministic engines only), "ollama" (a local open-source model
    # served by Ollama) or "openai_compatible" (any local server with an OpenAI-style /v1/chat/completions endpoint:
    # llama.cpp server, vLLM, LM Studio, ...). Local providers send nothing outside this machine/network.
    llm_provider: Literal["anthropic", "ollama", "openai_compatible"] = "anthropic"
    anthropic_api_key: str = ""
    llm_model: str = "claude-opus-5-5"
    llm_enabled: bool = True
    local_llm_url: str = "http://127.0.0.1:11434"  # Ollama root, or the OpenAI-compatible base URL ending in /v1
    local_llm_model: str = "qwen2.5:14b"
    local_llm_api_key: str = ""  # only if your local server requires one (vLLM --api-key, ...)
    local_llm_context: int = 16384  # tokens; Ollama's num_ctx. Prompts that won't fit fall back to the rule-based engines.
    local_llm_timeout: int = 300

    # Embeddings (local, CPU). Empty model disables semantic scoring.
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_cache_dir: str = str(Path(__file__).resolve().parents[2] / ".cache" / "fastembed")

    # Email delivery (SMTP). Empty host => emails are recorded but not sent (status = 'not_configured').
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "TalentPilot AI <no-reply@talentpilot.local>"
    smtp_starttls: bool = True

    # Google OAuth / Gmail
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8491/api/email/oauth/google/callback"
    frontend_url: str = "http://localhost:3491"

    # LinkedIn: "Sign In with LinkedIn using OpenID Connect" (self-serve product). Links the student's LinkedIn identity.
    # LinkedIn gives apps no messaging or connections API, so referral messages are always sent by the student.
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    linkedin_redirect_uri: str = "http://localhost:3491/api/connections/linkedin/callback"

    # GitHub OAuth app (read:user only: public repositories). GITHUB_TOKEN is an optional server token that raises the
    # public-API rate limit for repository analysis and example search (60 -> 5,000 requests/hour).
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:3491/api/connections/github/callback"
    github_token: str = ""

    # InterviewForge (mock interviews, DSA practice, subject tests), served on this origin under /forge.
    # Single sign-on: TalentPilot signs a 60-second, single-use token with this shared secret (same value in
    # InterviewForge's TALENTPILOT_SSO_SECRET). Empty => the practice area shows "not configured".
    forge_sso_secret: str = ""
    forge_path: str = "/forge"
    # Where the API can reach InterviewForge directly, for the admin health check (compose: http://forge:4600).
    forge_url: str = "http://127.0.0.1:4600"
    # Ed25519 key that signs skill evidence (verified badges), as a base64url 32-byte seed:
    #   python -c "import secrets,base64; print(base64.urlsafe_b64encode(secrets.token_bytes(32)).decode())"
    # Empty => derived from ENCRYPTION_KEY (or JWT_SECRET in development). Changing it invalidates issued badges.
    evidence_signing_key: str = ""

    # Payments (Razorpay)
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    # Web push (VAPID)
    vapid_public_key: str = ""
    vapid_private_key: str = ""

    # Worker
    worker_poll_seconds: float = 2.0
    default_monitor_minutes: int = 60

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def llm_available(self) -> bool:
        if not self.llm_enabled:
            return False
        if self.llm_provider == "anthropic":
            return bool(self.anthropic_api_key)
        return bool(self.local_llm_url and self.local_llm_model)

    @property
    def llm_label(self) -> str:
        return self.llm_model if self.llm_provider == "anthropic" else f"{self.llm_provider}:{self.local_llm_model}"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if not s.database_url:
        raise RuntimeError("DATABASE_URL is not set. Add it to backend/.env (see .env.example)")
    if not s.jwt_secret and not s.is_production:
        import logging
        import secrets

        logging.getLogger("talentpilot.config").warning(
            "JWT_SECRET is not set: using a random per-process secret (logins reset on restart). Set it in backend/.env.")
        s.jwt_secret = secrets.token_urlsafe(48)
    if s.is_production:
        # Fail at startup, not on the first upload: resumes and OAuth tokens are encrypted with ENCRYPTION_KEY.
        if len(s.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET must be set to a random value of at least 32 characters in production")
        try:
            from cryptography.fernet import Fernet

            Fernet(s.encryption_key)
        except Exception:
            raise RuntimeError("ENCRYPTION_KEY must be set to a Fernet key in production (see .env.example)") from None
        if s.debug:
            raise RuntimeError("DEBUG must be false in production")
        if any(dev in s.database_url for dev in (":talentpilot_dev@", ":postgres@", ":password@")):
            raise RuntimeError("DATABASE_URL uses a development/default password; set a strong POSTGRES_PASSWORD in production")
        # Credentialed CORS: never a wildcard, and never plain http for a public host (localhost is allowed for the
        # production-mode smoke test in CI).
        local = ("http://localhost", "http://127.0.0.1")
        bad_origins = [o for o in s.cors_origin_list
                       if o == "*" or not (o.startswith("https://") or o.startswith(local))]
        if bad_origins:
            raise RuntimeError(f"CORS_ORIGINS must list explicit https:// origins in production (got {bad_origins})")
    return s


settings = get_settings()
