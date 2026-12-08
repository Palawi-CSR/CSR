"""Gate register."""

import asyncio
import re
import time
from datetime import date, timedelta

from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections
from app.models.registers import GateEntryCreate
from app.services.goods import goods_by_entry, iso_date
from app.services.photos import decode_photo, save_photo
from app.services.repository import insert_document, list_documents, new_id, next_sequence

# Unique registration ID given to every new gate register entry: PLW-000001, PLW-000002, ...
REGISTRATION_ID_PREFIX = "PLW"
GATE_PHOTO_URL = "/files/gate-photos"


def _is_filter(value: str | None) -> bool:
    return bool(value) and value != "All"


# Gate register
# The free Atlas tier sends the whole gate register (about 1 MB) slowly, often 5-40 s, so the
# list and its goods are kept in memory: reloaded every few minutes and after each new entry.
GATE_CACHE_SECONDS = 300
_gate_cache: dict = {"at": 0.0, "entries": None, "goods": None}
_gate_lock = asyncio.Lock()


def invalidate_gate_cache() -> None:
    _gate_cache["at"] = 0.0


async def cached_gate_register(db: AsyncDatabase) -> tuple[list[dict], dict[str, dict]]:
    """All gate entries (newest first) and their goods, from memory when fresh."""
    async with _gate_lock:
        if _gate_cache["entries"] is None or time.monotonic() - _gate_cache["at"] > GATE_CACHE_SECONDS:
            entries = await list_documents(db[collections.GATE_REGISTER])
            _gate_cache["goods"] = await goods_by_entry(db, entries)
            _gate_cache["entries"] = entries
            _gate_cache["at"] = time.monotonic()
        return _gate_cache["entries"], _gate_cache["goods"]


SEARCH_FIELDS = ("registrationId", "visitorName", "address", "city", "state", "mobileNo", "extraRemark")


async def list_gate_register(
    db: AsyncDatabase,
    search: str | None,
    remark: str | None,
    goods_category: str | None = None,
    goods_item: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
) -> list[dict]:
    """Gate entries, newest first, each with the goods read from its remark. Goods and date
    filters: category / item name as in the goods catalog, dates as YYYY-MM-DD."""
    all_entries, goods = await cached_gate_register(db)
    entries = all_entries
    if search:
        needle = search.strip().lower()
        entries = [e for e in entries if any(needle in str(e.get(f) or "").lower() for f in SEARCH_FIELDS)]
    if _is_filter(remark):
        entries = [e for e in entries if e.get("remarks") == remark]
    entries = [{**e, **goods.get(e.get("id"), {"goods": []})} for e in entries]
    if _is_filter(goods_category):
        entries = [e for e in entries if any(g["category"] == goods_category for g in e["goods"])]
    if _is_filter(goods_item):
        entries = [e for e in entries if any(g["item"] == goods_item for g in e["goods"])]
    if date_from or date_to:
        def in_range(e: dict) -> bool:
            day = iso_date(e.get("date") or "")
            return bool(day) and (not date_from or day >= date_from) and (not date_to or day <= date_to)
        entries = [e for e in entries if in_range(e)]
    return entries


def _mobile_digits(mobile: str | None) -> str:
    """Last 10 digits of a usable mobile number, or "" for blanks like "Not Provided" or "-"."""
    digits = re.sub(r"\D", "", mobile or "")
    return digits[-10:] if len(digits) >= 10 else ""


def _name_key(name: str | None) -> str:
    return " ".join((name or "").lower().split())


async def gate_visitor_history(db: AsyncDatabase, name: str, mobile: str | None) -> dict:
    """Every gate register visit by one person, newest first.

    Families often share one mobile number, so a visit counts as the same person when the
    name matches (ignoring case and spacing) and the mobile numbers match or one is missing.
    """
    key = _name_key(name)
    mobile_key = _mobile_digits(mobile)
    all_entries, _ = await cached_gate_register(db)
    same_name = [entry for entry in all_entries if _name_key(entry.get("visitorName")) == key]
    visits = [
        entry
        for entry in same_name
        if not mobile_key or not _mobile_digits(entry.get("mobileNo")) or _mobile_digits(entry.get("mobileNo")) == mobile_key
    ]

    # Other people registered on the same number (usually family members).
    others: dict[str, dict] = {}
    if mobile_key:
        for entry in all_entries:
            if mobile_key[-6:] not in (entry.get("mobileNo") or ""):
                continue
            other_key = _name_key(entry.get("visitorName"))
            if other_key == key or _mobile_digits(entry.get("mobileNo")) != mobile_key:
                continue
            item = others.setdefault(other_key, {"name": entry.get("visitorName", "").strip(), "visits": 0})
            item["visits"] += 1

    return {
        "visits": visits,
        "sharedMobile": sorted(others.values(), key=lambda o: -o["visits"]),
    }


_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_VISIT_DATE = re.compile(r"^\s*(\d{1,2})-([A-Za-z]{3})[A-Za-z]*-(\d{2}|\d{4})\s*$")


def _parse_visit_date(value: str | None) -> date | None:
    """ "30-Sep-26" (also "30-Sept-26" or "30-Sep-2026") -> date, or None if it can't be read."""
    match = _VISIT_DATE.match(value or "")
    if not match or match[2].lower() not in _MONTHS:
        return None
    year = int(match[3]) + (2000 if len(match[3]) == 2 else 0)
    try:
        return date(year, _MONTHS.index(match[2].lower()) + 1, int(match[1]))
    except ValueError:
        return None


async def gate_visit_stats(db: AsyncDatabase, day: date) -> dict:
    """Gate register entries on `day`, in its week (Monday to `day`) and in its month (1st to `day`)."""
    week_start = day - timedelta(days=day.weekday())
    month_start = day.replace(day=1)
    start = min(week_start, month_start)
    # Only fetch entries from the months the counts can touch (dates are stored as "DD-Mon-YY").
    months = {(start.year, start.month), (day.year, day.month)}
    month_pattern = "|".join(f"{_MONTHS[m - 1]}[a-z]*-(?:{y % 100:02d}|{y})" for y, m in months)
    cursor = db[collections.GATE_REGISTER].find(
        {"date": {"$regex": rf"-(?:{month_pattern})\s*$", "$options": "i"}}, {"_id": 0, "date": 1}
    )
    counts = {"today": 0, "week": 0, "month": 0}
    async for entry in cursor:
        visit = _parse_visit_date(entry.get("date"))
        if not visit or visit > day:
            continue
        counts["today"] += visit == day
        counts["week"] += visit >= week_start
        counts["month"] += visit >= month_start
    return {**counts, "date": day.isoformat(), "weekStart": week_start.isoformat(), "monthStart": month_start.isoformat()}


_DOB = re.compile(r"^\s*(\d{1,2})\s*/\s*(\d{1,2})(?:\s*/\s*(\d{4}))?")


async def gate_birthdays(db: AsyncDatabase, day: date) -> list[dict]:
    """Gate register visitors whose birthday is on `day` (day and month), one row per person.

    Dates of birth are written day/month/year as in the paper register; the year is optional.
    """
    prefix = {"$regex": rf"^\s*0?{day.day}\s*/\s*0?{day.month}(\D|$)"}
    people: dict[tuple[str, str], dict] = {}
    # Newest first, so the first entry seen for a person holds their latest details.
    for entry in await list_documents(db[collections.GATE_REGISTER], {"dateOfBirth": prefix}):
        match = _DOB.match(entry.get("dateOfBirth") or "")
        if not match or (int(match[1]), int(match[2])) != (day.day, day.month):
            continue
        mobile = _mobile_digits(entry.get("mobileNo"))
        key = (_name_key(entry.get("visitorName")), mobile)
        if key in people:
            people[key]["visits"] += 1
            continue
        year = int(match[3]) if match[3] else None
        people[key] = {
            "name": (entry.get("visitorName") or "").strip(),
            "mobileNo": mobile or "",
            "dateOfBirth": entry.get("dateOfBirth"),
            "age": day.year - year if year and 1900 < year <= day.year else None,
            "address": entry.get("city") or entry.get("address") or "",
            "lastVisit": entry.get("date"),
            "visits": 1,
        }
    return sorted(people.values(), key=lambda p: p["name"].lower())


async def create_gate_entry(db: AsyncDatabase, payload: GateEntryCreate) -> dict:
    # Check the photo before taking a registration number, so a bad upload does not use one up.
    photo = decode_photo(payload.photo) if payload.photo else None
    registration_id = f"{REGISTRATION_ID_PREFIX}-{await next_sequence(db, collections.GATE_REGISTER):06d}"

    photo_url = None
    if photo:
        filename = await save_photo(db, photo, registration_id)
        photo_url = f"{GATE_PHOTO_URL}/{filename}"

    collection = db[collections.GATE_REGISTER]
    entry = {
        "id": new_id("gate"),
        "registrationId": registration_id,
        "srNo": await collection.count_documents({}) + 1,
        **payload.model_dump(exclude={"photo"}),
        "address": payload.address or payload.city or "Pandharpur",
        "date": payload.date or date.today().strftime("%d-%b-%y"),
        "photoUrl": photo_url,
    }
    created = await insert_document(collection, entry)
    invalidate_gate_cache()
    return created

