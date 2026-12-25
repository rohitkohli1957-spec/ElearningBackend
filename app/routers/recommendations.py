from fastapi import APIRouter, Header, HTTPException

from app.core.database import connection
from app.repositories.recommendations import learner_recommendations, related_courses

router = APIRouter(prefix="/api/v1", tags=["Recommendations"])


@router.get("/courses/{course_id}/related", response_model=list[str])
def get_related_courses(course_id: str) -> list[str]:
    with connection() as conn:
        return related_courses(conn.cursor(), course_id)


@router.get("/me/recommendations", response_model=list[str])
def get_recommendations(x_learner_id: str | None = Header(default=None)) -> list[str]:
    if not x_learner_id:
        raise HTTPException(status_code=401, detail="X-Learner-Id header is required")
    with connection() as conn:
        return learner_recommendations(conn.cursor(), x_learner_id)
