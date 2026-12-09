from __future__ import annotations

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from .config import settings
from .db import get_db
from .routers.ai import router as ai_router
from .routers.analytics import router as analytics_router
from .routers.auth import router as auth_router
from .routers.claims import router as claims_router
from .routers.communities import router as communities_router
from .routers.documents import router as documents_router
from .routers.events import router as events_router
from .routers.geography import router as geography_router
from .routers.gis import router as gis_router
from .routers.portals import router as portals_router
from .routers.reports import router as reports_router
from .routers.schemes import router as schemes_router
from .routers.tasks import router as tasks_router
from .schemas import HealthResponse
from .services.ai_service import ollama_service

app = FastAPI(
    title="FRA Atlas API",
    version="1.0.0",
    description="AI-Powered Geospatial Decision Support System for Forest Rights Act (FRA 2006) Implementation.",
)

origins = [x.strip() for x in settings.cors_origins.split(",") if x.strip()]
for default_origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
    if default_origin not in origins:
        origins.append(default_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(geography_router)
app.include_router(claims_router)
app.include_router(communities_router)
app.include_router(documents_router)
app.include_router(schemes_router)
app.include_router(gis_router)
app.include_router(analytics_router)
app.include_router(ai_router)
app.include_router(reports_router)
app.include_router(tasks_router)
app.include_router(portals_router)
app.include_router(events_router)


@app.get("/api/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db_ok = False
    postgis_ver: str | None = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
        pg_row = db.execute(text("SELECT PostGIS_Version()")).first()
        if pg_row:
            postgis_ver = str(pg_row[0])
    except Exception:
        db_ok = False

    ollama_ok = ollama_service.is_available(timeout=1.0)
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        database_connected=db_ok,
        postgis_version=postgis_ver,
        ollama_connected=ollama_ok,
        ollama_model=settings.ollama_model,
    )
