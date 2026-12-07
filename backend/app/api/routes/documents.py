"""Document library: list documents by section and download their files.

Head office and Sanjeevani registers (RESTRICTED_SECTIONS) need a Super Admin session token
to list them, download them and read their typed entries. Downloads support single byte ranges, capped at 4 MB per
response so large files also work on Vercel.
"""

from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Header, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import Database, OptionalSession
from app.core.security import SUPER_ADMIN_ROLE
from app.services import documents

router = APIRouter(prefix="/documents", tags=["documents"])


def _ensure_allowed(section: str, session: dict | None) -> None:
    if section in documents.RESTRICTED_SECTIONS and (session is None or session.get("role") != SUPER_ADMIN_ROLE):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Super Admin sign-in required",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("")
async def list_documents(
    db: Database,
    session: OptionalSession,
    section: Annotated[str, Query(pattern="^(legal|proposals|head_office|sanjeevani|registers)$")],
) -> list[dict]:
    _ensure_allowed(section, session)
    return await documents.list_documents(db, section)


@router.get("/{doc_id}/entries")
async def document_entries(doc_id: str, db: Database, session: OptionalSession) -> dict:
    """Typed-in entries of a scanned register: {note, tables: [{title?, titleMr?, columns, rows}]}."""
    doc = await documents.get_document(db, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _ensure_allowed(doc["section"], session)
    entries = await documents.get_entries(db, doc_id)
    if entries is None:
        raise HTTPException(status_code=404, detail="No typed entries for this register")
    return {"note": entries.get("note"), "tables": entries["tables"]}


@router.get("/{doc_id}/file")
async def download_document(
    doc_id: str,
    db: Database,
    session: OptionalSession,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    doc = await documents.get_document(db, doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    _ensure_allowed(doc["section"], session)
    if not doc.get("fileId"):
        raise HTTPException(status_code=404, detail="Only typed entries exist for this register (no scan)")

    size = doc["size"]
    headers = {
        "Accept-Ranges": "bytes",
        "Content-Disposition": f"inline; filename*=UTF-8''{quote(doc['fileName'])}",
        # Restricted files must not be kept by shared caches.
        "Cache-Control": "private, no-store" if doc["section"] in documents.RESTRICTED_SECTIONS else "private, max-age=3600",
    }
    try:
        byte_range = documents.parse_range(range_header, size)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_416_REQUESTED_RANGE_NOT_SATISFIABLE,
            headers={"Content-Range": f"bytes */{size}"},
        ) from None

    if byte_range is None:
        headers["Content-Length"] = str(size)
        return StreamingResponse(documents.stream_file(db, doc), media_type=doc["contentType"], headers=headers)

    start, end = byte_range
    data = await documents.read_range(db, doc, start, end)
    headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return Response(content=data, status_code=206, media_type=doc["contentType"], headers=headers)
