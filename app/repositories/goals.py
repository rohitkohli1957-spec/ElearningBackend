import psycopg


def list_goals(cursor: psycopg.Cursor, learner_id: str) -> list[tuple]:
    cursor.execute("SELECT goal_id, goal_type, title, description, target_date, status FROM goals.learner_goals WHERE learner_id = %s AND status <> 'archived' ORDER BY created_at DESC", (learner_id,))
    return cursor.fetchall()


def create_goal(cursor: psycopg.Cursor, learner_id: str, goal: object) -> tuple:
    cursor.execute("INSERT INTO goals.learner_goals (learner_id, goal_type, title, description, target_date) VALUES (%s, %s, %s, %s, %s) RETURNING goal_id, goal_type, title, description, target_date, status", (learner_id, goal.goal_type, goal.title, goal.description, goal.target_date))
    return cursor.fetchone()


def list_career_paths(cursor: psycopg.Cursor) -> list[tuple]:
    cursor.execute("SELECT cp.career_path_id, cp.title, cp.description, COALESCE(array_agg(cpc.course_id ORDER BY cpc.sort_order) FILTER (WHERE cpc.course_id IS NOT NULL), '{}') FROM goals.career_paths cp LEFT JOIN goals.career_path_courses cpc ON cpc.career_path_id = cp.career_path_id WHERE cp.status = 'active' GROUP BY cp.career_path_id ORDER BY cp.title")
    return cursor.fetchall()


def goal_courses(cursor: psycopg.Cursor, learner_id: str, goal_id: str) -> list[str] | None:
    cursor.execute("SELECT 1 FROM goals.learner_goals WHERE goal_id = %s AND learner_id = %s", (goal_id, learner_id))
    if cursor.fetchone() is None:
        return None
    cursor.execute("SELECT course_id FROM goals.learner_goal_courses WHERE goal_id = %s ORDER BY created_at", (goal_id,))
    return [str(row[0]) for row in cursor.fetchall()]
