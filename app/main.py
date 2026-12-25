import os
from contextlib import contextmanager
from typing import Iterator

import psycopg
from fastapi import FastAPI, HTTPException, Query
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
