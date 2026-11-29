"""Fetch TED notices into MongoDB without the API (no admin token needed).

    python scripts/ingest_tenders.py --days 60
    python scripts/ingest_tenders.py --days 2 --awards   # tenders + Diavgeia awards
    python scripts/ingest_tenders.py --no-match          # skip the rematch of every company

Defaults come from INGEST_DAYS / INGEST_AWARDS, so the cron job needs no flags.

Same pipeline as POST /tenders/ingest. Also the entrypoint for the ingest cron job.
After the tenders, matches are recomputed for every company (new tenders in, expired out).
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sentry_sdk  # noqa: E402

from app.core.logging import configure_logging  # noqa: E402
from app.core.observability import init_sentry  # noqa: E402
from app.ingestion.scheduler import (  # noqa: E402
    ingest_awards_pipeline,
    ingest_pipeline,
    rematch_companies,
)
from app.repositories.mongo import close_client  # noqa: E402


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--days",
        type=int,
        default=int(os.getenv("INGEST_DAYS", "1")),
        choices=range(1, 61),
        metavar="1-60",
    )
    parser.add_argument(
        "--awards",
        action="store_true",
        default=os.getenv("INGEST_AWARDS", "").lower() in ("1", "true", "yes"),
        help="also ingest Diavgeia awards",
    )
    parser.add_argument(
        "--no-match",
        dest="match",
        action="store_false",
        default=os.getenv("INGEST_MATCH", "true").lower() in ("1", "true", "yes"),
        help="skip recomputing matches",
    )
    args = parser.parse_args()
    configure_logging()
    init_sentry()
    since = datetime.now(UTC) - timedelta(days=args.days)
    failed = False
    try:
        count = await ingest_pipeline(since=since)
        print(f"ingested {count} tenders ({args.days} days)")
        if args.match:
            counts, match_failed = await rematch_companies()
            print(f"rematched {len(counts)} companies: {counts}")
            if match_failed:  # each failure is already in Sentry via logger.exception
                print(f"rematch failed for: {', '.join(match_failed)}", file=sys.stderr)
                failed = True
        if args.awards:
            # Awards failing must not hide a good tender run, but the job exits non-zero.
            try:
                awards = await ingest_awards_pipeline(since=since)
                print(f"ingested {awards} awards ({args.days} days)")
            except Exception as exc:
                print(f"awards ingest failed: {type(exc).__name__}: {exc}", file=sys.stderr)
                sentry_sdk.capture_exception(exc)
                failed = True
    finally:
        await close_client()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
