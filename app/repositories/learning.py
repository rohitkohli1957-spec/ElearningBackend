from typing import Any

import psycopg


def find_published_course(cursor: psycopg.Cursor, course_id: str) -> bool:
    cursor.execute("SELECT 1 FROM catalog.published_courses WHERE course_id = %s AND status = 'published'", (course_id,))
    return cursor.fetchone() is not None


def find_enrollment(cursor: psycopg.Cursor, learner_id: str, course_id: str) -> tuple | None:
    cursor.execute("SELECT enrollment_id, status, enrolled_at FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s", (learner_id, course_id))
    return cursor.fetchone()


def create_enrollment(cursor: psycopg.Cursor, learner_id: str, course_id: str, provider_reference: str) -> tuple:
    cursor.execute("INSERT INTO enrollment.enrollments (learner_id, course_id) VALUES (%s, %s) RETURNING enrollment_id, status, enrolled_at", (learner_id, course_id))
    enrollment_id, status, enrolled_at = cursor.fetchone()
    cursor.execute("INSERT INTO enrollment.enrollment_transactions (enrollment_id, provider_reference) VALUES (%s, %s)", (enrollment_id, provider_reference))
    cursor.execute("INSERT INTO learning.course_progress (enrollment_id) VALUES (%s)", (enrollment_id,))
    return enrollment_id, status, enrolled_at


def list_enrollments(cursor: psycopg.Cursor, learner_id: str) -> list[tuple]:
    cursor.execute("""SELECT e.enrollment_id, e.course_id, e.status, e.enrolled_at,
        COALESCE(cp.percent_complete, 0), COALESCE(cp.completed_lessons, 0),
        COALESCE(cp.total_required_lessons, 0), next_lesson.lesson_id
      FROM enrollment.enrollments e
      LEFT JOIN learning.course_progress cp ON cp.enrollment_id = e.enrollment_id
      LEFT JOIN LATERAL (
        SELECT l.lesson_id
        FROM authoring.lessons l
        JOIN authoring.course_sections s ON s.section_id = l.section_id
        JOIN authoring.course_drafts d ON d.draft_id = s.draft_id
        JOIN catalog.published_courses c ON c.draft_id = d.draft_id
        LEFT JOIN learning.lesson_progress lp
          ON lp.enrollment_id = e.enrollment_id AND lp.lesson_id = l.lesson_id
        WHERE c.course_id = e.course_id AND l.is_required
          AND COALESCE(lp.is_complete, false) = false
        ORDER BY s.sort_order, l.sort_order
        LIMIT 1
      ) next_lesson ON true
      WHERE e.learner_id = %s ORDER BY e.enrolled_at DESC""", (learner_id,))
    return cursor.fetchall()


def has_course_access(cursor: psycopg.Cursor, learner_id: str, course_id: str) -> bool:
    cursor.execute("SELECT 1 FROM enrollment.enrollments WHERE learner_id = %s AND course_id = %s AND status IN ('active','completed')", (learner_id, course_id))
    return cursor.fetchone() is not None


def find_learner_enrollment(cursor: psycopg.Cursor, enrollment_id: str, learner_id: str) -> tuple | None:
    cursor.execute("SELECT course_id FROM enrollment.enrollments WHERE enrollment_id = %s AND learner_id = %s", (enrollment_id, learner_id))
    return cursor.fetchone()


def lesson_belongs_to_course(cursor: psycopg.Cursor, lesson_id: str, course_id: str) -> bool:
    cursor.execute("SELECT 1 FROM authoring.lessons l JOIN authoring.course_sections s ON s.section_id = l.section_id JOIN authoring.course_drafts d ON d.draft_id = s.draft_id JOIN catalog.published_courses c ON c.draft_id = d.draft_id WHERE l.lesson_id = %s AND c.course_id = %s", (lesson_id, course_id))
    return cursor.fetchone() is not None


def progress_event_exists(cursor: psycopg.Cursor, client_event_id: str) -> bool:
    cursor.execute("SELECT progress_id FROM learning.lesson_progress WHERE client_event_id = %s", (client_event_id,))
    return cursor.fetchone() is not None


def upsert_lesson_progress(cursor: psycopg.Cursor, enrollment_id: str, lesson_id: str, update: Any) -> None:
    cursor.execute("INSERT INTO learning.lesson_progress (enrollment_id, lesson_id, client_event_id, client_version, position_seconds, percent_complete, is_complete) VALUES (%s, %s, %s, %s, %s, %s, %s) ON CONFLICT (enrollment_id, lesson_id) DO UPDATE SET client_version = GREATEST(learning.lesson_progress.client_version, EXCLUDED.client_version), position_seconds = GREATEST(learning.lesson_progress.position_seconds, EXCLUDED.position_seconds), percent_complete = GREATEST(learning.lesson_progress.percent_complete, EXCLUDED.percent_complete), is_complete = learning.lesson_progress.is_complete OR EXCLUDED.is_complete, last_activity_at = now()", (enrollment_id, lesson_id, update.client_event_id, update.client_version, update.position_seconds, update.percent_complete, update.is_complete))


def recalculate_course_progress(cursor: psycopg.Cursor, enrollment_id: str, course_id: str) -> tuple:
    cursor.execute("UPDATE learning.course_progress cp SET completed_lessons = (SELECT count(*) FROM learning.lesson_progress WHERE enrollment_id = %s AND is_complete), total_required_lessons = (SELECT count(*) FROM authoring.lessons l JOIN authoring.course_sections s ON s.section_id = l.section_id JOIN authoring.course_drafts d ON d.draft_id = s.draft_id JOIN catalog.published_courses c ON c.draft_id = d.draft_id WHERE c.course_id = %s AND l.is_required), updated_at = now() WHERE cp.enrollment_id = %s", (enrollment_id, course_id, enrollment_id))
    cursor.execute("UPDATE learning.course_progress SET percent_complete = CASE WHEN total_required_lessons = 0 THEN 0 ELSE (completed_lessons * 100.0 / total_required_lessons) END, is_complete = total_required_lessons > 0 AND completed_lessons >= total_required_lessons, completed_at = CASE WHEN total_required_lessons > 0 AND completed_lessons >= total_required_lessons THEN COALESCE(completed_at, now()) ELSE completed_at END WHERE enrollment_id = %s RETURNING percent_complete, is_complete", (enrollment_id,))
    return cursor.fetchone()
