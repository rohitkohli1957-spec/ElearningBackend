import json

import psycopg


def quiz_for_lesson(cursor: psycopg.Cursor, lesson_id: str) -> tuple | None:
    cursor.execute("SELECT quiz_id, lesson_id, title FROM assessment.quizzes WHERE lesson_id = %s AND status = 'published'", (lesson_id,))
    quiz = cursor.fetchone()
    if not quiz:
        return None
    cursor.execute("SELECT question_id, question_text, options, sort_order FROM assessment.quiz_questions WHERE quiz_id = %s ORDER BY sort_order", (quiz[0],))
    return quiz, cursor.fetchall()


def submit_attempt(cursor: psycopg.Cursor, quiz_id: str, learner_id: str, enrollment_id: str, answers: dict[str, str]) -> tuple:
    cursor.execute("SELECT question_id, correct_option FROM assessment.quiz_questions WHERE quiz_id = %s", (quiz_id,))
    questions = cursor.fetchall()
    score = 0 if not questions else sum(1 for question_id, correct in questions if answers.get(str(question_id)) == str(correct).strip('"')) * 100 / len(questions)
    cursor.execute("INSERT INTO assessment.assessment_attempts (quiz_id, learner_id, enrollment_id, score) VALUES (%s, %s, %s, %s) RETURNING attempt_id, submitted_at", (quiz_id, learner_id, enrollment_id, score))
    attempt_id, submitted_at = cursor.fetchone()
    for question_id, correct in questions:
        selected = answers.get(str(question_id))
        cursor.execute("INSERT INTO assessment.assessment_answers (attempt_id, question_id, selected_option, is_correct) VALUES (%s, %s, %s::jsonb, %s)", (attempt_id, question_id, json.dumps(selected), selected == str(correct).strip('"')))
    return attempt_id, submitted_at, score
