from fastapi import APIRouter, Depends

from app.core.database import connection
from app.core.dependencies import current_user_id
from app.repositories.recommendations import learner_recommendations, related_courses

router = APIRouter(prefix="/api/v1", tags=["Recommendations"])


@router.get("/courses/{course_id}/related", response_model=list[str])
def get_related_courses(course_id: str) -> list[str]:
    with connection() as conn:
        return related_courses(conn.cursor(), course_id)


@router.get("/me/recommendations", response_model=list[str])
def get_recommendations(user_id: str = Depends(current_user_id)) -> list[str]:
    with connection() as conn:
        return learner_recommendations(conn.cursor(), user_id)
