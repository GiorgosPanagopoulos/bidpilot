import sentry_sdk

from app.core.settings import settings


def init_sentry() -> bool:
    """Start Sentry when SENTRY_DSN is set. No-op in local dev and tests."""
    if not settings.sentry_dsn:
        return False
    # Errors only, no tracing (free tier). FastAPI, Starlette and logging integrations
    # are auto-enabled; only 5xx and logger.error reach Sentry.
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.environment,
        data_collection={
            "user_info": False,
            # /auth/login carries passwords
            "http_bodies": [],
            # tender text and draft output
            "gen_ai": {"inputs": False, "outputs": False},
            # the settings object repr holds API keys
            "stack_frame_variables": False,
        },
    )
    return True
