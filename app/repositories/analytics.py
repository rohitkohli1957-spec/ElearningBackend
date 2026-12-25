import psycopg


def record_view(cursor: psycopg.Cursor, course_id: str, learner_id: str | None) -> None:
    cursor.execute("INSERT INTO analytics.course_views (course_id, learner_id) VALUES (%s, %s)", (course_id, learner_id))


def course_analytics(cursor: psycopg.Cursor, course_id: str) -> tuple:
    cursor.execute("SELECT COUNT(*) FROM analytics.course_views WHERE course_id = %s", (course_id,))
    views = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM enrollment.enrollments WHERE course_id = %s", (course_id,))
    enrollments = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM enrollment.enrollments WHERE course_id = %s AND status = 'completed'", (course_id,))
    completions = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM certification.certificates WHERE course_id = %s", (course_id,))
    certificates = cursor.fetchone()[0]
    cursor.execute("SELECT AVG(rating) FROM reviews.course_reviews WHERE course_id = %s AND status = 'approved'", (course_id,))
    rating = cursor.fetchone()[0]
    return course_id, views, enrollments, completions, certificates, float(rating) if rating is not None else None
