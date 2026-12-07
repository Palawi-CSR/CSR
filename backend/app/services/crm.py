"""CSR partners, donors, pipeline, interactions and contributions."""

from datetime import date

from pymongo.asynchronous.database import AsyncDatabase

from app.db import collections
from app.models.crm import (
    CsrPartnerCreate,
    CsrPartnerUpdate,
    DonorCreate,
    InteractionCreate,
    PipelineItemCreate,
    PipelineItemUpdate,
)
from app.services.repository import contains, insert_document, list_documents, new_id, update_document


# CSR partners
async def list_csr_partners(
    db: AsyncDatabase,
    search: str | None = None,
    priority: str | None = None,
    status: str | None = None,
    focus_area: str | None = None,
) -> list[dict]:
    query: dict = {}
    if search:
        fields = ("companyName", "sector", "primaryContactName", "eligibilityNotes", "nextStep")
        query["$or"] = [{field: contains(search)} for field in fields]
    # The screen sends "All" when a filter is not set.
    if priority and priority != "All":
        query["priority"] = priority
    if status and status != "All":
        query["status"] = status
    if focus_area and focus_area != "All":
        query["focusAreas"] = focus_area
    return await list_documents(db[collections.CSR_PARTNERS], query)


async def create_csr_partner(db: AsyncDatabase, payload: CsrPartnerCreate) -> dict:
    today = date.today().isoformat()
    partner = {"id": new_id("partner"), **payload.model_dump(), "updatedAt": today, "lastInteractionDate": today}
    return await insert_document(db[collections.CSR_PARTNERS], partner)


async def update_csr_partner(db: AsyncDatabase, partner_id: str, payload: CsrPartnerUpdate) -> dict | None:
    return await update_document(
        db[collections.CSR_PARTNERS], partner_id, {**payload.to_document(), "updatedAt": date.today().isoformat()}
    )


async def delete_csr_partner(db: AsyncDatabase, partner_id: str) -> None:
    await db[collections.CSR_PARTNERS].delete_one({"id": partner_id})


# Donors
async def list_donors(db: AsyncDatabase) -> list[dict]:
    return await list_documents(db[collections.DONORS])


async def create_donor(db: AsyncDatabase, payload: DonorCreate) -> dict:
    return await insert_document(db[collections.DONORS], {"id": new_id("donor"), **payload.to_document()})


# Pipeline
async def list_pipeline(db: AsyncDatabase) -> list[dict]:
    return await list_documents(db[collections.PIPELINE])


async def create_pipeline_item(db: AsyncDatabase, payload: PipelineItemCreate) -> dict:
    return await insert_document(db[collections.PIPELINE], {"id": new_id("pipe"), **payload.to_document()})


async def update_pipeline_item(db: AsyncDatabase, item_id: str, payload: PipelineItemUpdate) -> dict | None:
    return await update_document(db[collections.PIPELINE], item_id, payload.to_document())


# Interactions
async def list_interactions(db: AsyncDatabase) -> list[dict]:
    return await list_documents(db[collections.INTERACTIONS])


async def create_interaction(db: AsyncDatabase, payload: InteractionCreate) -> dict:
    interaction = {"id": new_id("int"), "date": date.today().isoformat(), **payload.to_document()}
    return await insert_document(db[collections.INTERACTIONS], interaction)


# Contributions
async def list_contributions(db: AsyncDatabase) -> list[dict]:
    return await list_documents(db[collections.CONTRIBUTIONS])
