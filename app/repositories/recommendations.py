import psycopg


def related_courses(cursor: psycopg.Cursor, course_id: str) -> list[str]:
    cursor.execute("SELECT related_course_id FROM catalog.course_related_courses WHERE course_id = %s ORDER BY related_course_id", (course_id,))
    return [str(row[0]) for row in cursor.fetchall()]


def learner_recommendations(cursor: psycopg.Cursor, learner_id: str) -> list[str]:
    cursor.execute("""
        SELECT c.course_id
        FROM catalog.published_courses c
        LEFT JOIN enrollment.enrollments e ON e.course_id = c.course_id AND e.learner_id = %s
        LEFT JOIN analytics.course_metrics_daily m ON m.course_id = c.course_id
        WHERE c.status = 'published' AND e.enrollment_id IS NULL
        GROUP BY c.course_id
        ORDER BY COALESCE(SUM(m.views), 0) DESC, c.published_at DESC
        LIMIT 10
    """, (learner_id,))
    return [str(row[0]) for row in cursor.fetchall()]
