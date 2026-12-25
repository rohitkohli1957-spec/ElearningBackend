from fastapi import APIRouter, HTTPException, Query

from app.core.database import connection
from app.repositories.catalog import get_course, list_courses
from app.schemas.catalog import CourseResponse

router = APIRouter(prefix="/api/v1/courses", tags=["Courses"])


@router.get("", response_model=list[CourseResponse])
def browse_courses(query: str = Query(default="", max_length=160), level: str = Query(default="", max_length=32)) -> list[CourseResponse]:
    with connection() as conn:
        return list_courses(conn.cursor(), query, level)


@router.get("/{course_id}", response_model=CourseResponse)
def course_details(course_id: str) -> CourseResponse:
    with connection() as conn:
        course = get_course(conn.cursor(), course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course
