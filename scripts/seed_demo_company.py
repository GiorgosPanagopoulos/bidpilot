"""Create or overwrite the public demo company profile.

    python scripts/seed_demo_company.py

Idempotent. Run before create_user.py on a new database.
"""

from __future__ import annotations

import asyncio
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.company import CompanyProfile  # noqa: E402
from app.repositories.companies import upsert_company  # noqa: E402
from app.repositories.mongo import close_client  # noqa: E402

DEMO_COMPANY = CompanyProfile(
    id="demo-co",
    name="Ψηφιακές Λύσεις Αττικής ΑΕ - Demo",
    cpv_codes=["72000000", "48000000", "72262000", "80533100"],
    regions=["EL303", "EL301", "EL304"],
    annual_turnover=Decimal("5000000"),
    capacity_tags=[
        "ανάπτυξη λογισμικού",
        "ψηφιακός μετασχηματισμός",
        "πληροφοριακά συστήματα",
        "εκπαίδευση χρηστών",
    ],
)


async def main() -> int:
    try:
        profile = await upsert_company(DEMO_COMPANY)
    finally:
        await close_client()
    print(f"company {profile.id}: {profile.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
