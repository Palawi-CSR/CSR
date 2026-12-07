"""Load the real CRM records (app/db/seed_data/crm_records.json) into an existing database.

A fresh database gets these records from the startup seed. An existing one still holds the
old sample records (partner_1, donor_1, pipe_1, ...), so the seed skips it; this script
removes those samples and adds the real records.

Records are matched by id. Existing ids are left alone (edits made in the app are kept)
unless --overwrite is given. Records added through the app are never touched.

    python scripts/import_crm_records.py            # dry run: show what would change
    python scripts/import_crm_records.py --apply
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import AsyncMongoClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.seed import ensure_indexes, load_crm_records  # noqa: E402

# The placeholder records that used to be seeded (they were not real organisations).
SAMPLE_IDS = {
    "csr_partners": ["partner_1", "partner_2"],
    "donors": ["donor_1", "donor_2"],
    "pipeline": ["pipe_1", "pipe_2"],
    "interactions": ["int_1"],
    "contributions": ["cont_1"],
}


async def main(apply: bool, overwrite: bool) -> None:
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri)
    db = client[settings.mongodb_db_name]
    if apply:
        await ensure_indexes(db)
    try:
        for name, records in load_crm_records().items():
            collection = db[name]
            samples = await collection.count_documents({"id": {"$in": SAMPLE_IDS.get(name, [])}})
            existing = {doc["id"] async for doc in collection.find({"id": {"$in": [r["id"] for r in records]}}, {"id": 1})}
            new = sum(r["id"] not in existing for r in records)
            replaced = len(existing) if overwrite else 0
            print(f"{name}: remove {samples} sample, add {new}, overwrite {replaced}, keep {len(existing) - replaced}")
            if not apply:
                continue
            if samples:
                await collection.delete_many({"id": {"$in": SAMPLE_IDS[name]}})
            # Same ordering as the seed: newest document first, all below records added in the app.
            for index, record in enumerate(records):
                if overwrite or record["id"] not in existing:
                    await collection.replace_one({"id": record["id"]}, {**record, "sort_key": -index}, upsert=True)
    finally:
        await client.close()
    if not apply:
        print("\nDry run only. Re-run with --apply to write these changes.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write to the database (default: dry run)")
    parser.add_argument("--overwrite", action="store_true", help="replace records that already exist (loses edits made in the app)")
    args = parser.parse_args()
    asyncio.run(main(args.apply, args.overwrite))
