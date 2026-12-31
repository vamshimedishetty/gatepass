"""GatePass — backend entry point (Milestone 11).

Teams, QR passes, Excel/CSV import, scanner, attendance
confirmation with duplicate protection, and dashboard stats.
Auth, exit/re-entry and distribution come later.
"""
import os
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.teams import router as teams_router
from app.api.qr_passes import router as qr_passes_router
from app.api.importer import router as import_router
from app.api.attendance import router as attendance_router
from app.api.auth import router as auth_router, users_router
from app.api.operations import router as operations_router
from app.api.distribution import router as distribution_router
from app.api.comms import router as comms_router
from app.api.food import router as food_router
from app.core.config import EXTRA_CORS_ORIGINS

app = FastAPI(title="GatePass API", version="1.2.0")

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(teams_router)
app.include_router(qr_passes_router)
app.include_router(import_router)
app.include_router(attendance_router)
app.include_router(operations_router)
app.include_router(distribution_router)
app.include_router(comms_router)
app.include_router(food_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin, "http://127.0.0.1:5173", *EXTRA_CORS_ORIGINS],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def health_payload() -> dict:
    return {
        "status": "ok",
        "service": "gatepass-api",
        "version": "1.2.0",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/health")
def api_health() -> dict:
    return health_payload()


@app.get("/health")
def health() -> dict:
    return health_payload()
