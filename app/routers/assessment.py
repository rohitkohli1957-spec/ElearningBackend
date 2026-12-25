from fastapi import APIRouter, Header, HTTPException

from app.core.database import connection
from app.repositories.assessment import quiz_for_lesson, submit_attempt
from app.schemas.assessment import AssessmentResult, AssessmentSubmission, QuizResponse, QuizQuestionResponse

router = APIRouter(prefix="/api/v1", tags=["Assessment"])


@router.get("/lessons/{lesson_id}/quiz", response_model=QuizResponse)
def get_quiz(lesson_id: str) -> QuizResponse:
    with connection() as conn:
        result = quiz_for_lesson(conn.cursor(), lesson_id)
    if not result:
        raise HTTPException(status_code=404, detail="Quiz not found")
    quiz, questions = result
    return QuizResponse(quiz_id=str(quiz[0]), lesson_id=str(quiz[1]), title=quiz[2], questions=[QuizQuestionResponse(question_id=str(row[0]), question_text=row[1], options=row[2], sort_order=row[3]) for row in questions])


@router.post("/quizzes/{quiz_id}/attempts", response_model=AssessmentResult, status_code=201)
def submit_quiz(quiz_id: str, submission: AssessmentSubmission, enrollment_id: str, x_learner_id: str | None = Header(default=None)) -> AssessmentResult:
    if not x_learner_id:
        raise HTTPException(status_code=401, detail="X-Learner-Id header is required")
    with connection() as conn:
        with conn.cursor() as cursor:
            attempt_id, submitted_at, score = submit_attempt(cursor, quiz_id, x_learner_id, enrollment_id, submission.answers)
    return AssessmentResult(attempt_id=str(attempt_id), quiz_id=quiz_id, score=float(score), submitted_at=submitted_at.isoformat())
