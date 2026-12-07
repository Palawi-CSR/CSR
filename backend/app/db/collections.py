"""MongoDB collection names, in one place."""

GATE_REGISTER = "gate_register"
CSR_PARTNERS = "csr_partners"
DONORS = "donors"
PIPELINE = "pipeline"
INTERACTIONS = "interactions"
CONTRIBUTIONS = "contributions"
INVENTORY = "inventory"
TASKS = "tasks"
MATERIAL_DISTRIBUTION = "material_distribution"
STAFF_ATTENDANCE = "staff_attendance"
WHATSAPP_MESSAGES = "whatsapp_messages"
WHATSAPP_TEMPLATES = "whatsapp_templates"
EMPLOYEES = "employees"
DONATION_RECEIPTS = "donation_receipts"
IMPACT_REPORTS = "impact_reports"
# Sequence counters ({_id: <name>, seq: <int>}); not in ALL because it has no id/sort_key.
COUNTERS = "counters"
# Gate register photos ({_id: <file name>, contentType, data}); not in ALL for the same reason.
GATE_PHOTOS = "gate_photos"
# Document library metadata (legal certificates, proposals, head office registers); the files
# themselves are in the GridFS bucket below. Filled by scripts/import_documents.py, not seeded.
DOCUMENTS = "documents"
DOCUMENT_FILES_BUCKET = "document_files"
# Typed-in (transcribed) entries of scanned registers: {documentId, note, tables}. Served with
# the same access rules as the document itself.
DOCUMENT_ENTRIES = "document_entries"

ALL = (
    GATE_REGISTER,
    CSR_PARTNERS,
    DONORS,
    PIPELINE,
    INTERACTIONS,
    CONTRIBUTIONS,
    INVENTORY,
    TASKS,
    MATERIAL_DISTRIBUTION,
    STAFF_ATTENDANCE,
    WHATSAPP_MESSAGES,
    WHATSAPP_TEMPLATES,
    EMPLOYEES,
    DONATION_RECEIPTS,
    IMPACT_REPORTS,
)
