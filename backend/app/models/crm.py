"""CSR partners, donors, pipeline and interaction payloads."""

from app.models.base import OpenModel


class CsrPartnerCreate(OpenModel):
    """A CSR partner as the CSR Partner Database screen sends it (extra fields are kept)."""

    companyName: str = "New Partner"
    sector: str = ""
    annualCsrBudget: float = 0
    maxGrantAmount: float = 0
    focusAreas: list[str] = []
    eligibilityNotes: str = ""
    priority: str = "Medium"
    status: str = "Prospective"
    sourceLink: str = ""
    primaryContactName: str = ""
    primaryContactEmail: str = ""
    primaryContactPhone: str = ""
    nextStep: str = ""
    nextStepDueDate: str = ""
    matchScore: int = 0


class CsrPartnerUpdate(OpenModel):
    pass


class DonorCreate(OpenModel):
    pass


class PipelineItemCreate(OpenModel):
    pass


class PipelineItemUpdate(OpenModel):
    pass


class InteractionCreate(OpenModel):
    pass
