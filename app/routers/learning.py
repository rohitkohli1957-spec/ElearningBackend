from fastapi import APIRouter, Header, HTTPException

from app.core.database import connection
from app.repositories.catalog import get_course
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
            cursor.execute("SELECT course_id FROM catalog.published_courses WHERE course_id = %s AND status = 'published'", (course_id,))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Course not found")
            cursor.execute("SELECT enrollment_id, status, enrolled_at FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s", (learner, course_id))
            existing = cursor.fetchone()
            if existing:
                return EnrollmentResponse(enrollment_id=str(existing[0]), course_id=course_id, status=existing[1], enrolled_at=existing[2].isoformat())
            cursor.execute("INSERT INTO enrollment.enrollments (learner_id, course_id) VALUES (%s, %s) RETURNING enrollment_id, status, enrolled_at", (learner, course_id))
            enrollment_id, status, enrolled_at = cursor.fetchone()
            cursor.execute("INSERT INTO enrollment.enrollment_transactions (enrollment_id, provider_reference) VALUES (%s, %s)", (enrollment_id, idempotency_key or f"simulated-{enrollment_id}"))
            cursor.execute("INSERT INTO learning.course_progress (enrollment_id) VALUES (%s)", (enrollment_id,))
        return EnrollmentResponse(enrollment_id=str(enrollment_id), course_id=course_id, status=status, enrolled_at=enrolled_at.isoformat())


@router.get("/api/v1/me/enrollments", response_model=list[EnrollmentResponse])
def my_enrollments(x_learner_id: str | None = Header(default=None)) -> list[EnrollmentResponse]:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT e.enrollment_id, e.course_id, e.status, e.enrolled_at, COALESCE(cp.percent_complete, 0) FROM enrollment.enrollments e LEFT JOIN learning.course_progress cp ON cp.enrollment_id = e.enrollment_id WHERE e.learner_id = %s ORDER BY e.enrolled_at DESC", (learner,))
            return [EnrollmentResponse(enrollment_id=str(r[0]), course_id=str(r[1]), status=r[2], enrolled_at=r[3].isoformat(), progress_percent=float(r[4])) for r in cursor.fetchall()]


@router.get("/api/v1/courses/{course_id}/content", response_model=CourseResponse)
def course_content(course_id: str, x_learner_id: str | None = Header(default=None)) -> CourseResponse:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s AND status IN ('active','completed')", (learner, course_id))
            if cursor.fetchone() is None:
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
            cursor.execute("SELECT course_id FROM enrollment.enrollments WHERE enrollment_id = %s AND learner_id = %s", (enrollment_id, learner))
            enrollment = cursor.fetchone()
            if enrollment is None:
                raise HTTPException(status_code=404, detail="Enrollment not found")
            cursor.execute("SELECT 1 FROM authoring.lessons l JOIN authoring.course_sections s ON s.section_id = l.section_id JOIN authoring.course_drafts d ON d.draft_id = s.draft_id JOIN catalog.published_courses c ON c.draft_id = d.draft_id WHERE l.lesson_id = %s AND c.course_id = %s", (lesson_id, enrollment[0]))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=404, detail="Lesson not found in course")
            cursor.execute("SELECT progress_id FROM learning.lesson_progress WHERE client_event_id = %s", (update.client_event_id,))
            if cursor.fetchone() is None:
                cursor.execute("INSERT INTO learning.lesson_progress (enrollment_id, lesson_id, client_event_id, client_version, position_seconds, percent_complete, is_complete) VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (enrollment_id, lesson_id) DO UPDATE SET client_version = GREATEST(learning.lesson_progress.client_version, EXCLUDED.client_version), position_seconds = GREATEST(learning.lesson_progress.position_seconds, EXCLUDED.position_seconds), percent_complete = GREATEST(learning.lesson_progress.percent_complete, EXCLUDED.percent_complete), is_complete = learning.lesson_progress.is_complete OR EXCLUDED.is_complete, last_activity_at = now()", (enrollment_id, lesson_id, update.client_event_id, update.client_version, update.position_seconds, update.percent_complete, update.is_complete))
            cursor.execute("UPDATE learning.course_progress cp SET completed_lessons = (SELECT count(*) FROM learning.lesson_progress WHERE enrollment_id = %s AND is_complete), total_required_lessons = (SELECT count(*) FROM authoring.lessons l JOIN authoring.course_sections s ON s.section_id = l.section_id JOIN authoring.course_drafts d ON d.draft_id = s.draft_id JOIN catalog.published_courses c ON c.draft_id = d.draft_id WHERE c.course_id = %s AND l.is_required), updated_at = now() WHERE cp.enrollment_id = %s", (enrollment_id, enrollment[0], enrollment_id))
            cursor.execute("UPDATE learning.course_progress SET percent_complete = CASE WHEN total_required_lessons = 0 THEN 0 ELSE (completed_lessons * 100.0 / total_required_lessons) END, is_complete = total_required_lessons > 0 AND completed_lessons >= total_required_lessons, completed_at = CASE WHEN total_required_lessons > 0 AND completed_lessons >= total_required_lessons THEN COALESCE(completed_at, now()) ELSE completed_at END WHERE enrollment_id = %s RETURNING percent_complete, is_complete", (enrollment_id,))
            progress = cursor.fetchone()
        return {"enrollment_id": enrollment_id, "lesson_id": lesson_id, "percent_complete": float(progress[0]), "course_complete": progress[1]}
