"""Fetch TED notices into MongoDB without the API (no admin token needed).

    python scripts/ingest_tenders.py --days 60

Same pipeline as POST /tenders/ingest. Also the entrypoint for the ingest cron job.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.logging import configure_logging  # noqa: E402
from app.ingestion.scheduler import ingest_pipeline  # noqa: E402
from app.repositories.mongo import close_client  # noqa: E402


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=1, choices=range(1, 61), metavar="1-60")
    args = parser.parse_args()
    configure_logging()
    try:
        count = await ingest_pipeline(since=datetime.now(UTC) - timedelta(days=args.days))
    finally:
        await close_client()
    print(f"ingested {count} tenders ({args.days} days)")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
