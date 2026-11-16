from __future__ import annotations

import logging
from datetime import UTC, datetime

from app.core.exceptions import DemoQuotaExceededError
from app.core.settings import settings
from app.models.user import User
from app.repositories.demo_usage import decrement_usage, increment_usage

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(UTC)


async def _consume(user: User, kind: str, limit: int) -> str | None:
    """Count one run against a demo user's daily budget for `kind`.

    Returns the UTC day that was charged (for refunds), or None for non-demo users.
    """
    if not user.is_demo:
        return None
    now = _utc_now()
    day = now.strftime("%Y-%m-%d")
    count = await increment_usage(user.id, day, now, kind)
    if count > limit:
        # Over-limit attempts don't count, so the stored value stays meaningful.
        await decrement_usage(user.id, day, kind)
        logger.info("demo quota exceeded user=%s kind=%s day=%s", user.id, kind, day)
        raise DemoQuotaExceededError()
    return day


async def _refund(user: User, day: str, kind: str) -> None:
    try:
        await decrement_usage(user.id, day, kind)
    except Exception as exc:
        logger.warning("demo quota refund failed: %s", exc)


async def consume_draft_quota(user: User) -> str | None:
    return await _consume(user, "drafts", settings.demo_daily_drafts)


async def refund_draft_quota(user: User, day: str) -> None:
    await _refund(user, day, "drafts")


async def consume_match_quota(user: User) -> str | None:
    return await _consume(user, "matches", settings.demo_daily_matches)


async def refund_match_quota(user: User, day: str) -> None:
    await _refund(user, day, "matches")
