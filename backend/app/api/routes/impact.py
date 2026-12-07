"""Funder impact reports (Give.do half-yearly and annual reports): read-only."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import Database
from app.db import collections
from app.services.repository import HIDDEN_FIELDS, list_documents

router = APIRouter(prefix="/impact-reports", tags=["impact reports"])


@router.get("")
async def list_impact_reports(db: Database) -> list[dict]:
    reports = await list_documents(db[collections.IMPACT_REPORTS])
    return sorted(reports, key=lambda r: r.get("periodStart", ""), reverse=True)


@router.get("/{report_id}")
async def get_impact_report(report_id: str, db: Database) -> dict:
    report = await db[collections.IMPACT_REPORTS].find_one({"id": report_id}, HIDDEN_FIELDS)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Impact report not found")
    return report
