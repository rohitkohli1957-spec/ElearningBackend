import uuid

import psycopg


def learner_course_progress(cursor: psycopg.Cursor, learner_id: str, course_id: str) -> tuple | None:
    cursor.execute("SELECT cp.is_complete FROM learning.course_progress cp JOIN enrollment.enrollments e ON e.enrollment_id = cp.enrollment_id WHERE e.learner_id = %s AND e.course_id = %s", (learner_id, course_id))
    return cursor.fetchone()


def find_certificate(cursor: psycopg.Cursor, learner_id: str, course_id: str) -> tuple | None:
    cursor.execute("SELECT certificate_id, course_id, certificate_number, issued_at, verification_status FROM certification.certificates WHERE learner_id = %s AND course_id = %s", (learner_id, course_id))
    return cursor.fetchone()


def issue_certificate(cursor: psycopg.Cursor, learner_id: str, course_id: str) -> tuple:
    cursor.execute("INSERT INTO certification.certificates (learner_id, course_id, certificate_number) VALUES (%s, %s, %s) RETURNING certificate_id, course_id, certificate_number, issued_at, verification_status", (learner_id, course_id, f"LY-{uuid.uuid4().hex[:12].upper()}"))
    return cursor.fetchone()
