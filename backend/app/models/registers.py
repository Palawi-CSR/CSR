"""Gate register payloads."""

from app.models.base import FallbackModel


class GateEntryCreate(FallbackModel):
    date: str | None = None  # defaults to today, e.g. "19-Nov-26"
    visitorName: str = "Anonymous Visitor"
    dateOfBirth: str = "N/A"  # e.g. "4/5/1990", as written in the paper register
    mobileNo: str = "Not Provided"
    address: str = ""  # area / village; falls back to the city
    state: str = ""
    city: str = ""
    remarks: str = "Visit"
    extraRemark: str = ""  # donation / remarks, e.g. "Jwari- 30 kg, Gahu- 30 kg"
    # Optional photo as a data URL: "data:image/jpeg;base64,...". Not stored as-is.
    photo: str | None = None

