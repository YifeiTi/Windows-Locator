import logging
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_session
from app.schemas.health import HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])


@router.get("/health")
def get_health(session: Annotated[Session, Depends(get_session)]) -> HealthResponse:
    """Liveness: 200 whenever the API is running. `database` says whether Postgres answers."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Health check could not reach the database")
        return HealthResponse(status="ok", database="unavailable")
    return HealthResponse(status="ok", database="ok")
