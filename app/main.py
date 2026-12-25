import os
from contextlib import contextmanager
from typing import Iterator

import psycopg
from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(title="Elearning API", summary="Backend API for the Learnerly learning app.", description="PostgreSQL-backed course catalogue API.", version="0.3.0", openapi_url="/openapi.json", docs_url="/docs", redoc_url="/redoc")


def database_url() -> str:
    value = os.getenv("DATABASE_URL")
    if not value:
        raise RuntimeError("DATABASE_URL must be configured")
    return value


@contextmanager
def connection() -> Iterator[psycopg.Connection]:
    with psycopg.connect(database_url()) as conn:
        yield conn


class Lesson(BaseModel):
    id: str
    title: str
    video_id: str | None = None
    duration: str
    description: str = ""
    content_type: str
    is_preview: bool = False


class Course(BaseModel):
    id: str = Field(description="Stable course identifier")
    title: str
    subtitle: str
    description: str
    category: str
    level: str
    language: str
    thumbnail_url: str
    lessons: list[Lesson]
    skills: list[str] = []
    learning_outcomes: list[str] = []


class EnrollmentResponse(BaseModel):
    enrollment_id: str
    course_id: str
    status: str
    enrolled_at: str
    progress_percent: float = 0


class ProgressUpdate(BaseModel):
    client_event_id: str
    client_version: int = Field(ge=1)
    position_seconds: int = Field(default=0, ge=0)
    percent_complete: float = Field(default=0, ge=0, le=100)
    is_complete: bool = False


def learner_id(value: str | None) -> str:
    if not value:
        raise HTTPException(status_code=401, detail="X-Learner-Id header is required")
    return value


COURSE_QUERY = """
SELECT c.course_id, c.title, c.subtitle, c.description, c.level, c.language,
       c.thumbnail_url, COALESCE(MAX(cat.name), 'Uncategorized') AS category,
       l.lesson_id, l.title, ci.youtube_video_id, ci.duration_seconds,
       l.lesson_type, l.is_preview
FROM catalog.published_courses c
LEFT JOIN catalog.course_categories cc ON cc.course_id = c.course_id
LEFT JOIN catalog.categories cat ON cat.category_id = cc.category_id
LEFT JOIN authoring.course_drafts d ON d.draft_id = c.draft_id
LEFT JOIN authoring.course_sections s ON s.draft_id = d.draft_id
LEFT JOIN authoring.lessons l ON l.section_id = s.section_id
LEFT JOIN authoring.content_items ci ON ci.lesson_id = l.lesson_id
WHERE c.status = 'published'
  AND (%s = '' OR c.title ILIKE '%%' || %s || '%%' OR c.description ILIKE '%%' || %s || '%%')
  AND (%s = '' OR c.level = %s)
GROUP BY c.course_id, c.title, c.subtitle, c.description, c.level, c.language,
         c.thumbnail_url, l.lesson_id, l.title, ci.youtube_video_id,
         ci.duration_seconds, l.lesson_type, l.is_preview, s.sort_order, l.sort_order
ORDER BY c.published_at DESC, s.sort_order, l.sort_order
"""


def course_rows(cursor: psycopg.Cursor, query: str, params: tuple) -> list[Course]:
    cursor.execute(query, params)
    courses: dict[str, dict] = {}
    for row in cursor.fetchall():
        course_id, title, subtitle, description, level, language, thumbnail, category, lesson_id, lesson_title, video_id, duration_seconds, content_type, is_preview = row
        course = courses.setdefault(str(course_id), {"id": str(course_id), "title": title, "subtitle": subtitle, "description": description, "category": category, "level": level, "language": language, "thumbnail_url": thumbnail, "lessons": [], "skills": [], "learning_outcomes": []})
        if lesson_id is not None:
            course["lessons"].append(Lesson(id=str(lesson_id), title=lesson_title, video_id=video_id, duration=f"{max(1, round((duration_seconds or 0) / 60))} min", content_type=content_type, is_preview=is_preview))
    return [Course(**course) for course in courses.values()]


@app.get("/health", tags=["System"], summary="Check API health")
def health() -> dict[str, str]:
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "service": "elearning-backend", "version": app.version}


@app.get("/api/v1/courses", response_model=list[Course], tags=["Courses"])
def list_courses(query: str = Query(default="", max_length=160), level: str = Query(default="", max_length=32)) -> list[Course]:
    with connection() as conn:
        return course_rows(conn.cursor(), COURSE_QUERY, (query, query, query, level, level))


@app.get("/api/v1/courses/{course_id}", response_model=Course, tags=["Courses"])
def get_course(course_id: str) -> Course:
    query = COURSE_QUERY.replace("WHERE c.status = 'published'", "WHERE c.status = 'published' AND c.course_id = %s")
    with connection() as conn:
        courses = course_rows(conn.cursor(), query, (course_id, "", "", "", "", ""))
    if not courses:
        raise HTTPException(status_code=404, detail="Course not found")
    return courses[0]


@app.post("/api/v1/courses/{course_id}/enroll", response_model=EnrollmentResponse, status_code=201, tags=["Enrollment"])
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
                return EnrollmentResponse(enrollment_id=str(existing[0]), course_id=course_id, status=existing[1], enrolled_at=existing[2].isoformat(), progress_percent=0)
            cursor.execute("INSERT INTO enrollment.enrollments (learner_id, course_id) VALUES (%s, %s) RETURNING enrollment_id, status, enrolled_at", (learner, course_id))
            enrollment_id, status, enrolled_at = cursor.fetchone()
            cursor.execute("INSERT INTO enrollment.enrollment_transactions (enrollment_id, provider_reference) VALUES (%s, %s)", (enrollment_id, idempotency_key or f"simulated-{enrollment_id}"))
            cursor.execute("INSERT INTO learning.course_progress (enrollment_id) VALUES (%s)", (enrollment_id,))
        return EnrollmentResponse(enrollment_id=str(enrollment_id), course_id=course_id, status=status, enrolled_at=enrolled_at.isoformat())


@app.get("/api/v1/me/enrollments", response_model=list[EnrollmentResponse], tags=["Enrollment"])
def my_enrollments(x_learner_id: str | None = Header(default=None)) -> list[EnrollmentResponse]:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT e.enrollment_id, e.course_id, e.status, e.enrolled_at,
                       COALESCE(cp.percent_complete, 0)
                FROM enrollment.enrollments e
                LEFT JOIN learning.course_progress cp ON cp.enrollment_id = e.enrollment_id
                WHERE e.learner_id = %s ORDER BY e.enrolled_at DESC
            """, (learner,))
            return [EnrollmentResponse(enrollment_id=str(row[0]), course_id=str(row[1]), status=row[2], enrolled_at=row[3].isoformat(), progress_percent=float(row[4])) for row in cursor.fetchall()]


@app.get("/api/v1/courses/{course_id}/content", response_model=Course, tags=["Learning"])
def course_content(course_id: str, x_learner_id: str | None = Header(default=None)) -> Course:
    learner = learner_id(x_learner_id)
    with connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s AND status IN ('active','completed')", (learner, course_id))
            if cursor.fetchone() is None:
                raise HTTPException(status_code=403, detail="Active enrollment required")
    return get_course(course_id)


@app.put("/api/v1/me/enrollments/{enrollment_id}/lessons/{lesson_id}/progress", tags=["Learning"])
def update_progress(enrollment_id: str, lesson_id: str, update: ProgressUpdate, x_learner_id: str | None = Header(default=None)) -> dict[str, object]:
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
                cursor.execute("""
                    INSERT INTO learning.lesson_progress (enrollment_id, lesson_id, client_event_id, client_version, position_seconds, percent_complete, is_complete)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (enrollment_id, lesson_id) DO UPDATE SET
                      client_version = GREATEST(learning.lesson_progress.client_version, EXCLUDED.client_version),
                      position_seconds = GREATEST(learning.lesson_progress.position_seconds, EXCLUDED.position_seconds),
                      percent_complete = GREATEST(learning.lesson_progress.percent_complete, EXCLUDED.percent_complete),
                      is_complete = learning.lesson_progress.is_complete OR EXCLUDED.is_complete,
                      last_activity_at = now()
                """, (enrollment_id, lesson_id, update.client_event_id, update.client_version, update.position_seconds, update.percent_complete, update.is_complete))
            cursor.execute("""
                UPDATE learning.course_progress cp SET
                  completed_lessons = (SELECT count(*) FROM learning.lesson_progress WHERE enrollment_id = %s AND is_complete),
                  total_required_lessons = (SELECT count(*) FROM authoring.lessons l JOIN authoring.course_sections s ON s.section_id = l.section_id JOIN authoring.course_drafts d ON d.draft_id = s.draft_id JOIN catalog.published_courses c ON c.draft_id = d.draft_id WHERE c.course_id = %s AND l.is_required),
                  updated_at = now()
                WHERE cp.enrollment_id = %s
            """, (enrollment_id, enrollment[0], enrollment_id))
            cursor.execute("""
                UPDATE learning.course_progress SET percent_complete = CASE WHEN total_required_lessons = 0 THEN 0 ELSE (completed_lessons * 100.0 / total_required_lessons) END,
                  is_complete = total_required_lessons > 0 AND completed_lessons >= total_required_lessons,
                  completed_at = CASE WHEN total_required_lessons > 0 AND completed_lessons >= total_required_lessons THEN COALESCE(completed_at, now()) ELSE completed_at END
                WHERE enrollment_id = %s RETURNING percent_complete, is_complete
            """, (enrollment_id,))
            progress = cursor.fetchone()
        return {"enrollment_id": enrollment_id, "lesson_id": lesson_id, "percent_complete": float(progress[0]), "course_complete": progress[1]}
