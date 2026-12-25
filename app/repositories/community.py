import psycopg


def create_review(cursor: psycopg.Cursor, learner_id: str, course_id: str, rating: int, text: str) -> tuple:
    cursor.execute("SELECT enrollment_id FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s", (learner_id, course_id))
    enrollment = cursor.fetchone()
    if enrollment is None:
        raise ValueError("Enrollment required")
    cursor.execute("INSERT INTO reviews.course_reviews (course_id, learner_id, enrollment_id, rating, review_text) VALUES (%s, %s, %s, %s, %s) RETURNING review_id, rating, review_text, status, created_at", (course_id, learner_id, enrollment[0], rating, text))
    return cursor.fetchone()


def list_reviews(cursor: psycopg.Cursor, course_id: str) -> list[tuple]:
    cursor.execute("SELECT review_id, rating, review_text, status, created_at FROM reviews.course_reviews WHERE course_id = %s AND status = 'approved' ORDER BY created_at DESC", (course_id,))
    return cursor.fetchall()


def rating_summary(cursor: psycopg.Cursor, course_id: str) -> tuple:
    cursor.execute("SELECT COALESCE(AVG(rating), 0), COUNT(*) FROM reviews.course_reviews WHERE course_id = %s AND status = 'approved'", (course_id,))
    return cursor.fetchone()


def set_bookmark(cursor: psycopg.Cursor, learner_id: str, course_id: str, bookmarked: bool) -> None:
    if bookmarked:
        cursor.execute("INSERT INTO reviews.course_bookmarks (learner_id, course_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", (learner_id, course_id))
    else:
        cursor.execute("DELETE FROM reviews.course_bookmarks WHERE learner_id = %s AND course_id = %s", (learner_id, course_id))


def list_bookmarks(cursor: psycopg.Cursor, learner_id: str) -> list[str]:
    cursor.execute("SELECT course_id FROM reviews.course_bookmarks WHERE learner_id = %s ORDER BY created_at DESC", (learner_id,))
    return [str(row[0]) for row in cursor.fetchall()]
