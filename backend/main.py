from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database.db import Base, engine, SessionLocal
from backend.database.migrations import ensure_schema_migrations
from backend.models import orm  # noqa: F401
from backend.routes.api import router as api_router
from backend.services.seed_service import seed_all_data, ensure_governance_extensions


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_schema_migrations(engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_all_data(db, force_reset=False)
        ensure_governance_extensions(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="CIVICNEXUS API",
    description="AI-Driven Predictive Panchayat Governance & Multi-Stakeholder Village Problem Resolution (PAI Theme 8)",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root():
    return {
        "name": "CIVICNEXUS Backend API",
        "theme": "PAI Theme 8 — Panchayat with Good Governance",
        "docs": "/docs",
        "health": "/api/health",
    }

