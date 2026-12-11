"""Error monitoring. A no-op unless SENTRY_DSN is set, so development and tests send nothing."""
import logging
from typing import Any

from app.core.config import settings

log = logging.getLogger("talentpilot.obs")

# Resumes, emails, OAuth tokens and candidate data pass through this app. Sentry 3.x
# dropped send_default_pii, so strip the carriers explicitly rather than trust defaults.
_STRIP_REQUEST = ("data", "headers", "cookies", "env")


def _scrub(event: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any]:
    req = event.get("request")
    if isinstance(req, dict):
        for key in _STRIP_REQUEST:
            req.pop(key, None)
    event.pop("user", None)
    return event


def init_sentry(component: str) -> bool:
    """Start Sentry for this process. Returns False when it is not configured."""
    if not settings.sentry_dsn:
        return False
    try:
        import sentry_sdk
    except ImportError:  # pragma: no cover - the dependency is optional at runtime
        log.warning("SENTRY_DSN is set but sentry-sdk is not installed")
        return False
    from sentry_sdk.integrations.logging import LoggingIntegration

    # A rate of 0 sends no traces at all, so an error arrives with no request
    # context. Sample lightly in production, fully in development.
    rate = settings.sentry_traces_sample_rate
    if not rate:
        rate = 0.1 if settings.is_production else 1.0

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        release=settings.app_version,
        traces_sample_rate=rate,
        max_request_body_size="never",
        before_send=_scrub,
        # Info logs here carry candidate and email detail, so forward warnings and above only.
        integrations=[LoggingIntegration(level=logging.WARNING, event_level=logging.ERROR)],
        # before_send only filters error events, not trace spans, so switch the
        # PII carriers off at collection time too. This SDK records LLM prompts
        # and responses by default; ours contain resumes and job descriptions.
        data_collection={
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "user_info": False,
            "http_bodies": [],
            "graphql": {"document": False, "variables": False},
            "stack_frame_variables": False,
        },
    )
    sentry_sdk.set_tag("component", component)
    log.info("sentry enabled for %s (%s)", component, settings.environment)
    return True
