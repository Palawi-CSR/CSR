"""Load typed-in (transcribed) register entries into MongoDB (`document_entries`).

The transcriptions are kept out of git, in backend/storage (they hold names, amounts and
medical details):

    storage/head_office_entries/doc_<id>.json   one file per head office register (by document id)
    storage/document_entries/doc_<id>.json      any other imported register (by document id)
    storage/register_entries/<manifest id>.json Sanjeevani and other registers, matched to the
                                                imported scan through storage/register_manifest.json

A file holds {note, columns, rows} or {note, tables: [{title?, titleMr?, columns, rows}]}.
A transcription whose register has no scan (e.g. attendance sheets) becomes an entry-only
document in the "registers" section, or in "sanjeevani" when the manifest says so.

Re-running replaces the entries with the current files (the files are the source of truth).

    python -m scripts.import_register_entries           # dry run
    python -m scripts.import_register_entries --apply
"""

import argparse
import asyncio
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import ASCENDING, AsyncMongoClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db import collections  # noqa: E402
from app.services.documents import RESTRICTED_SECTIONS  # noqa: E402

STORAGE = Path(__file__).resolve().parents[1] / "storage"
HEAD_OFFICE_DIR = STORAGE / "head_office_entries"
DOCUMENT_ENTRIES_DIR = STORAGE / "document_entries"
REGISTER_DIR = STORAGE / "register_entries"
MANIFEST = STORAGE / "register_manifest.json"
# Manifest categories that are Sanjeevani (medical) registers; the rest are general registers.
SANJEEVANI_CATEGORIES = {
    "OPD & Treatment": "opd",
    "Medicines & Stock": "medicines",
    "Health Monitoring": "monitoring",
    "Hygiene & Child Care": "hygiene",
    "Assets": "assets",
}


def load(path: Path) -> dict:
    data = json.loads(path.read_text("utf-8"))
    if "tables" not in data:
        data = {"note": data.get("note"), "tables": [{"columns": data["columns"], "rows": data["rows"]}]}
    return {"note": data.get("note"), "tables": data["tables"]}


async def main(apply: bool) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = get_settings()
    client = AsyncMongoClient(settings.mongodb_uri)
    db = client[settings.mongodb_db_name]
    docs, entries = db[collections.DOCUMENTS], db[collections.DOCUMENT_ENTRIES]
    if apply:
        await entries.create_index([("documentId", ASCENDING)], unique=True)

    plan: list[tuple[dict | None, dict, str]] = []  # (document to create or None, entries, label)

    for path in sorted([*HEAD_OFFICE_DIR.glob("doc_*.json"), *DOCUMENT_ENTRIES_DIR.glob("doc_*.json")]):
        doc = await docs.find_one({"id": path.stem}, {"id": 1, "title": 1})
        if doc is None:
            print(f"   ! no document {path.stem} (import the scan first)")
            continue
        plan.append((None, {"documentId": path.stem, **load(path)}, doc["title"]))

    manifest = {m["id"]: m for m in json.loads(MANIFEST.read_text("utf-8"))} if MANIFEST.is_file() else {}
    for path in sorted(REGISTER_DIR.glob("*.json")):
        meta = manifest.get(path.stem)
        doc = await docs.find_one({"manifestId": path.stem}, {"id": 1, "title": 1})
        new_doc = None
        if doc is None:
            if meta is None:
                print(f"   ! {path.name}: not in the register manifest")
                continue
            category = SANJEEVANI_CATEGORIES.get(meta["category"])
            section = "sanjeevani" if category else "registers"
            new_doc = {
                "id": f"doc_reg_{path.stem}",
                "section": section,
                # The manifest can place a register in its own library category (e.g. staff_material).
                "category": meta.get("libraryCategory") or category or "attendance_stores",
                "title": meta["titleEn"],
                "titleMr": meta["titleMr"],
                "period": meta.get("period"),
                "manifestId": path.stem,
                "fileName": "",
                "format": "TYPED",
                "size": 0,
                "sha256": f"entries-only:{path.stem}",
                "restricted": section in RESTRICTED_SECTIONS,
                "importedAt": datetime.now(UTC).isoformat(timespec="seconds"),
                "order": 0,
            }
            doc = new_doc
        plan.append((new_doc, {"documentId": doc["id"], **load(path)}, doc["title"]))

    for new_doc, entry, label in plan:
        rows = sum(len(t["rows"]) for t in entry["tables"])
        print(f"   {'new register + ' if new_doc else ''}{rows:4d} rows  {label}  ({entry['documentId']})")
        if apply:
            if new_doc:
                await docs.update_one({"id": new_doc["id"]}, {"$setOnInsert": new_doc}, upsert=True)
            await entries.replace_one({"documentId": entry["documentId"]}, entry, upsert=True)

    print(f"\n{'Loaded' if apply else 'Would load'} entries for {len(plan)} registers.")
    if not apply:
        print("Dry run only: add --apply to write.")
    await client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true")
    asyncio.run(main(parser.parse_args().apply))
