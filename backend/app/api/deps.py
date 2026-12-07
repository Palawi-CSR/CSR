from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.security import SUPER_ADMIN_ROLE, verify_token
from app.db.mongodb import get_database

Database = Annotated[AsyncDatabase, Depends(get_database)]


def session_from_header(authorization: str | None) -> dict | None:
    """The verified session in an "Authorization: Bearer <token>" header, or None."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return verify_token(get_settings(), authorization[7:].strip())


def optional_session(authorization: Annotated[str | None, Header()] = None) -> dict | None:
    return session_from_header(authorization)


def require_super_admin(authorization: Annotated[str | None, Header()] = None) -> dict:
    session = session_from_header(authorization)
    if session is None or session.get("role") != SUPER_ADMIN_ROLE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Super Admin sign-in required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return session


OptionalSession = Annotated[dict | None, Depends(optional_session)]
SuperAdmin = Annotated[dict, Depends(require_super_admin)]
