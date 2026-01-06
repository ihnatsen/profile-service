from fastapi import APIRouter
from sqlalchemy import text

from app.db.database import async_session_local

router = APIRouter()


@router.get("/health")
async def healthcheck():
    checks = {}

    try:
        async with async_session_local() as session:
            await session.execute(text("SELECT 1"))
            checks["database"] = True
    except Exception:
        checks["database"] = False

    status_ = "ok" if checks["database"] else "down"

    return {
        "service": "accounts",
        "status": status_,
        "checks": checks,
    }
