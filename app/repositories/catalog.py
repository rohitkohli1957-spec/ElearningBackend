import psycopg

from app.schemas.catalog import CategoryResponse, CourseResponse, LessonResponse

COURSE_QUERY = """
SELECT c.course_id, c.title, c.subtitle, c.description, c.level, c.language,
       c.thumbnail_url, COALESCE(MAX(cat.name), 'Uncategorized'), l.lesson_id,
       l.title, ci.youtube_video_id, ci.duration_seconds, l.lesson_type, l.is_preview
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


def list_courses(cursor: psycopg.Cursor, query: str = "", level: str = "", sort: str = "recent") -> list[CourseResponse]:
    order = "c.published_at DESC" if sort == "recent" else "COUNT(DISTINCT e.enrollment_id) DESC, c.published_at DESC"
    sql = COURSE_QUERY.replace("ORDER BY c.published_at DESC", f"ORDER BY {order}")
    if sort == "trending":
        sql = sql.replace("LEFT JOIN catalog.course_categories", "LEFT JOIN enrollment.enrollments e ON e.course_id = c.course_id\nLEFT JOIN catalog.course_categories")
    cursor.execute(sql, (query, query, query, level, level))
    return _map_courses(cursor.fetchall())


def list_categories(cursor: psycopg.Cursor) -> list[CategoryResponse]:
    cursor.execute("""SELECT c.category_id, c.name, COUNT(DISTINCT cc.course_id)
                     FROM catalog.categories c
                     LEFT JOIN catalog.course_categories cc ON cc.category_id = c.category_id
                     LEFT JOIN catalog.published_courses pc ON pc.course_id = cc.course_id AND pc.status = 'published'
                     GROUP BY c.category_id, c.name ORDER BY COUNT(DISTINCT cc.course_id) DESC, c.name""")
    return [CategoryResponse(id=str(row[0]), name=row[1], course_count=row[2]) for row in cursor.fetchall()]


def get_course(cursor: psycopg.Cursor, course_id: str) -> CourseResponse | None:
    cursor.execute(COURSE_QUERY.replace("WHERE c.status = 'published'", "WHERE c.status = 'published' AND c.course_id = %s"), (course_id, "", "", "", "", ""))
    courses = _map_courses(cursor.fetchall())
    return courses[0] if courses else None


def _map_courses(rows: list[tuple]) -> list[CourseResponse]:
    courses: dict[str, dict] = {}
    for row in rows:
        course_id, title, subtitle, description, level, language, thumbnail, category, lesson_id, lesson_title, video_id, duration_seconds, content_type, is_preview = row
        course = courses.setdefault(str(course_id), {"id": str(course_id), "title": title, "subtitle": subtitle, "description": description, "category": category, "level": level, "language": language, "thumbnail_url": thumbnail, "lessons": [], "skills": [], "learning_outcomes": []})
        if lesson_id is not None:
            course["lessons"].append(LessonResponse(id=str(lesson_id), title=lesson_title, video_id=video_id, duration=f"{max(1, round((duration_seconds or 0) / 60))} min", content_type=content_type, is_preview=is_preview))
    return [CourseResponse(**course) for course in courses.values()]
