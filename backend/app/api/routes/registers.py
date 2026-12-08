from datetime import date

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import Database
from app.models.registers import GateEntryCreate
from app.services import goods, registers
from app.services.photos import InvalidPhotoError

router = APIRouter(tags=["registers"])


@router.get("/gate-register")
async def list_gate_register(
    db: Database,
    search: str | None = None,
    remark: str | None = None,
    goods_category: str | None = Query(None, alias="goodsCategory"),
    goods_item: str | None = Query(None, alias="goodsItem"),
    date_from: str | None = Query(None, alias="from", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    date_to: str | None = Query(None, alias="to", pattern=r"^\d{4}-\d{2}-\d{2}$"),
) -> list[dict]:
    return await registers.list_gate_register(db, search, remark, goods_category, goods_item, date_from, date_to)


@router.get("/gate-register/visitor-history")
async def gate_visitor_history(db: Database, name: str, mobile: str | None = None) -> dict:
    return await registers.gate_visitor_history(db, name, mobile)


@router.get("/gate-register/visit-stats")
async def gate_visit_stats(db: Database, on: date | None = None) -> dict:
    """Visit counts for the day `on` (YYYY-MM-DD; the caller's local date), its week and its month."""
    return await registers.gate_visit_stats(db, on or date.today())


@router.get("/gate-register/goods-catalog")
async def gate_goods_catalog(db: Database) -> dict[str, list[str]]:
    """Goods categories and items found in the gate register, for the filter lists."""
    _, by_entry = await registers.cached_gate_register(db)
    return goods.goods_catalog(by_entry)


@router.get("/gate-register/birthdays")
async def gate_birthdays(db: Database, on: date | None = None) -> list[dict]:
    """Visitors with a birthday on `on` (YYYY-MM-DD; the caller's local date). Defaults to today."""
    return await registers.gate_birthdays(db, on or date.today())


@router.post("/gate-register", status_code=status.HTTP_201_CREATED)
async def create_gate_entry(payload: GateEntryCreate, db: Database) -> dict:
    try:
        return await registers.create_gate_entry(db, payload)
    except InvalidPhotoError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

