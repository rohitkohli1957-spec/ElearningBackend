from fastapi import APIRouter, Header, HTTPException

from app.core.database import connection
from app.repositories.catalog import get_course
from app.repositories.learning import create_enrollment, find_enrollment, find_learner_enrollment, find_published_course, has_course_access, lesson_belongs_to_course, list_enrollments, progress_event_exists, recalculate_course_progress, upsert_lesson_progress
from app.schemas.catalog import CourseResponse
from app.schemas.learning import EnrollmentResponse, ProgressUpdateRequest

router = APIRouter(tags=["Enrollment", "Learning"])


def learner_id(value: str | None) -> str:
    if not value:
        raise HTTPException(status_code=401, detail="X-Learner-Id header is required")
    return value


@router.post("/api/v1/courses/{course_id}/enroll", response_model=EnrollmentResponse, status_code=201)
def enroll(course_id: str, x_learner_id: str | None = Header(default=None), idempotency_key: str | None = Header(default=None)) -> EnrollmentResponse:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            if not find_published_course(cursor, course_id):
                raise HTTPException(status_code=404, detail="Course not found")
            existing = find_enrollment(cursor, learner, course_id)
            if existing:
                return EnrollmentResponse(enrollment_id=str(existing[0]), course_id=course_id, status=existing[1], enrolled_at=existing[2].isoformat())
            enrollment_id, status, enrolled_at = create_enrollment(cursor, learner, course_id, idempotency_key or f"simulated-{course_id}-{learner}")
        return EnrollmentResponse(enrollment_id=str(enrollment_id), course_id=course_id, status=status, enrolled_at=enrolled_at.isoformat())


@router.get("/api/v1/me/enrollments", response_model=list[EnrollmentResponse])
def my_enrollments(x_learner_id: str | None = Header(default=None)) -> list[EnrollmentResponse]:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            return [EnrollmentResponse(enrollment_id=str(r[0]), course_id=str(r[1]), status=r[2], enrolled_at=r[3].isoformat(), progress_percent=float(r[4])) for r in list_enrollments(cursor, learner)]


@router.get("/api/v1/courses/{course_id}/content", response_model=CourseResponse)
def course_content(course_id: str, x_learner_id: str | None = Header(default=None)) -> CourseResponse:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            if not has_course_access(cursor, learner, course_id):
                raise HTTPException(status_code=403, detail="Active enrollment required")
        course = get_course(conn.cursor(), course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.put("/api/v1/me/enrollments/{enrollment_id}/lessons/{lesson_id}/progress")
def update_progress(enrollment_id: str, lesson_id: str, update: ProgressUpdateRequest, x_learner_id: str | None = Header(default=None)) -> dict[str, object]:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            enrollment = find_learner_enrollment(cursor, enrollment_id, learner)
            if enrollment is None:
                raise HTTPException(status_code=404, detail="Enrollment not found")
            if not lesson_belongs_to_course(cursor, lesson_id, enrollment[0]):
                raise HTTPException(status_code=404, detail="Lesson not found in course")
            if not progress_event_exists(cursor, update.client_event_id):
                upsert_lesson_progress(cursor, enrollment_id, lesson_id, update)
            progress = recalculate_course_progress(cursor, enrollment_id, enrollment[0])
        return {"enrollment_id": enrollment_id, "lesson_id": lesson_id, "percent_complete": float(progress[0]), "course_complete": progress[1]}
