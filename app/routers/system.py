from fastapi import APIRouter, HTTPException

from app.core.database import connection

router = APIRouter(tags=["System"])


@router.get("/health", summary="Check API health")
def health() -> dict[str, str]:
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "service": "elearning-backend", "version": "0.3.0"}
