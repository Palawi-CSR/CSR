"""Donation receipt register.

Receipt numbers run per Indian financial year ("26-27" = April 2026 to March 2027), as on
the printed receipts ("Receipt PHP 26-27-776"). A unique index on (fy, receiptNo) makes a
number impossible to issue twice. Receipts are never deleted, only cancelled.
"""

from datetime import UTC, datetime

from pymongo import ASCENDING, DESCENDING, ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.db.collections import COUNTERS, DONATION_RECEIPTS
from app.models.receipts import ReceiptCreate, ReceiptUpdate
from app.services.repository import HIDDEN_FIELDS, contains, insert_document, new_id, update_document


class DuplicateReceiptNumber(Exception):
    pass


def financial_year(iso_date: str) -> str:
    """"2026-10-17" -> "26-27"."""
    year, month = int(iso_date[:4]), int(iso_date[5:7])
    start = year if month >= 4 else year - 1
    return f"{start % 100:02d}-{(start + 1) % 100:02d}"


async def ensure_indexes(db: AsyncDatabase) -> None:
    collection = db[DONATION_RECEIPTS]
    await collection.create_index([("fy", ASCENDING), ("receiptNo", ASCENDING)], unique=True)
    await collection.create_index([("fy", DESCENDING), ("receiptNo", DESCENDING)])


def _counter(fy: str) -> str:
    return f"receipt_{fy}"


async def _highest_number(db: AsyncDatabase, fy: str) -> int:
    latest = await db[DONATION_RECEIPTS].find_one({"fy": fy}, {"receiptNo": 1}, sort=[("receiptNo", DESCENDING)])
    return latest["receiptNo"] if latest else 0


async def next_number(db: AsyncDatabase, fy: str) -> int:
    """The number the next receipt of `fy` will get (a preview; nothing is reserved)."""
    counter = await db[COUNTERS].find_one({"_id": _counter(fy)})
    return max(counter["seq"] if counter else 0, await _highest_number(db, fy)) + 1


async def _take_number(db: AsyncDatabase, fy: str) -> int:
    # Never go below receipts already saved (e.g. older paper receipts entered by hand).
    await db[COUNTERS].update_one({"_id": _counter(fy)}, {"$max": {"seq": await _highest_number(db, fy)}}, upsert=True)
    counter = await db[COUNTERS].find_one_and_update(
        {"_id": _counter(fy)}, {"$inc": {"seq": 1}}, return_document=ReturnDocument.AFTER
    )
    return counter["seq"]


async def list_receipts(db: AsyncDatabase, fy: str | None = None, search: str | None = None) -> list[dict]:
    query: dict = {}
    if fy:
        query["fy"] = fy
    if search:
        query["$or"] = [{field: contains(search)} for field in ("donorName", "pan", "mobile", "remark", "txnRef")]
        if search.isdigit():
            query["$or"].append({"receiptNo": int(search)})
    cursor = db[DONATION_RECEIPTS].find(query, HIDDEN_FIELDS).sort([("fy", DESCENDING), ("receiptNo", DESCENDING)])
    return await cursor.to_list()


async def create_receipt(db: AsyncDatabase, payload: ReceiptCreate) -> dict:
    await ensure_indexes(db)
    fy = financial_year(payload.receiptDate)
    data = payload.model_dump(exclude={"receiptNo"})
    data["pan"] = data["pan"].strip().upper()
    for attempt in range(3):
        number = payload.receiptNo or await _take_number(db, fy)
        receipt = {
            "id": new_id("rcpt"),
            "fy": fy,
            "receiptNo": number,
            "fileName": f"Receipt PHP {fy}-{number}",
            "status": "issued",
            "createdAt": datetime.now(UTC).isoformat(timespec="seconds"),
            **data,
        }
        try:
            saved = await insert_document(db[DONATION_RECEIPTS], receipt)
        except DuplicateKeyError:
            if payload.receiptNo:
                raise DuplicateReceiptNumber(f"Receipt {fy}-{number} already exists") from None
            continue  # Another receipt took this number at the same moment: take the next one.
        if payload.receiptNo:
            # Keep automatic numbering ahead of hand-entered numbers.
            await db[COUNTERS].update_one({"_id": _counter(fy)}, {"$max": {"seq": number}}, upsert=True)
        saved.pop("_id", None)
        return saved
    raise DuplicateReceiptNumber("Could not assign a receipt number; please try again")


async def update_receipt(db: AsyncDatabase, receipt_id: str, payload: ReceiptUpdate) -> dict | None:
    updates = payload.model_dump(exclude_none=True)
    if "pan" in updates:
        updates["pan"] = updates["pan"].strip().upper()
    if updates:
        updates["updatedAt"] = datetime.now(UTC).isoformat(timespec="seconds")
    return await update_document(db[DONATION_RECEIPTS], receipt_id, updates)


async def summary(db: AsyncDatabase, fy: str) -> dict:
    pipeline = [
        {"$match": {"fy": fy, "status": "issued"}},
        {"$group": {"_id": None, "count": {"$sum": 1}, "total": {"$sum": "$amount"}, "donors": {"$addToSet": "$donorName"}}},
    ]
    rows = await (await db[DONATION_RECEIPTS].aggregate(pipeline)).to_list()
    row = rows[0] if rows else {"count": 0, "total": 0, "donors": []}
    return {"fy": fy, "count": row["count"], "total": row["total"], "donorCount": len(row["donors"]), "nextReceiptNo": await next_number(db, fy)}
