"""Donation receipt payloads."""

from typing import Literal

from pydantic import BaseModel, Field


class ReceiptBase(BaseModel):
    receiptDate: str = Field(description="ISO date printed on the receipt")
    donorName: str = Field(min_length=1)
    address: str = ""
    pan: str = ""
    mobile: str = ""
    email: str = ""
    donationType: Literal["monetary", "inkind"] = "monetary"
    amount: float = Field(ge=0)
    inKindDetails: str = ""
    paymentMode: str = ""
    txnRef: str = ""
    donationDate: str = ""
    remark: str = ""
    include80G: bool = True


class ReceiptCreate(ReceiptBase):
    # Leave empty to take the next number of the financial year; set it to record an older paper receipt.
    receiptNo: int | None = Field(default=None, ge=1)


class ReceiptUpdate(BaseModel):
    """Corrections to a saved receipt. The number and financial year never change."""

    receiptDate: str | None = None
    donorName: str | None = None
    address: str | None = None
    pan: str | None = None
    mobile: str | None = None
    email: str | None = None
    donationType: Literal["monetary", "inkind"] | None = None
    amount: float | None = Field(default=None, ge=0)
    inKindDetails: str | None = None
    paymentMode: str | None = None
    txnRef: str | None = None
    donationDate: str | None = None
    remark: str | None = None
    include80G: bool | None = None
    status: Literal["issued", "cancelled"] | None = None
    cancelReason: str | None = None
