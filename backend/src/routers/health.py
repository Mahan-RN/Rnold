from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from src.database import get_db

router = APIRouter(tags=["Health"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.get(
    "/ready",
    responses={503: {"description": "Database connection readiness check failed"}},
)
def readiness_check(db_session: DbSession) -> dict[str, str]:
    try:
        db_session.execute(text("SELECT 1"))
    except OperationalError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        )

    return {"status": "ready"}
