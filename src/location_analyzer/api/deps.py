"""
FastAPI dependency providers for sessions, ML, and application services.
"""

from __future__ import annotations

from typing import Generator, Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session, sessionmaker

from location_analyzer.application.predict_service import PredictService


def get_session_factory(request: Request) -> Optional[sessionmaker]:
    """Return the app-scoped SQLAlchemy session factory (may be None if DB failed)."""
    return getattr(request.app.state, "session_factory", None)


def get_db_session(
    session_factory: Optional[sessionmaker] = Depends(get_session_factory),
) -> Generator[Optional[Session], None, None]:
    """
    Yield a short-lived DB session when a factory is available.

    Routes that only need the factory for multi-session work should depend on
    get_session_factory instead.
    """
    if session_factory is None:
        yield None
        return
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_model_service(request: Request):
    """Return the eager-loaded V4 PredictionService from app state."""
    model_service = getattr(request.app.state, "model_service", None)
    if model_service is None:
        raise HTTPException(status_code=500, detail="PredictionService is offline.")
    return model_service


def get_predict_service(
    request: Request,
    model_service=Depends(get_model_service),
    session_factory: Optional[sessionmaker] = Depends(get_session_factory),
) -> PredictService:
    """Build a PredictService bound to the current app's model + DB factory."""
    return PredictService(
        model_service=model_service,
        session_factory=session_factory,
    )
