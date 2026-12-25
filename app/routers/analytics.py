from fastapi import APIRouter, Depends

from app.core.database import connection
from app.core.dependencies import current_user_id
from app.repositories.analytics import course_analytics, record_view
from app.schemas.analytics import CourseAnalyticsResponse

router = APIRouter(prefix="/api/v1", tags=["Analytics"])


@router.post("/courses/{course_id}/view", status_code=204)
def view_course(course_id: str, user_id: str = Depends(current_user_id)) -> None:
    with connection() as conn:
        record_view(conn.cursor(), course_id, user_id)


@router.get("/courses/{course_id}/analytics", response_model=CourseAnalyticsResponse)
def get_course_analytics(course_id: str) -> CourseAnalyticsResponse:
    with connection() as conn:
        row = course_analytics(conn.cursor(), course_id)
    return CourseAnalyticsResponse(course_id=str(row[0]), views=row[1], enrollments=row[2], completions=row[3], certificates_issued=row[4], average_rating=row[5])
