from pydantic import BaseModel, Field


class QuizQuestionResponse(BaseModel):
    question_id: str
    question_text: str
    options: list[str]
    sort_order: int


class QuizResponse(BaseModel):
    quiz_id: str
    lesson_id: str
    title: str
    questions: list[QuizQuestionResponse]


class AssessmentSubmission(BaseModel):
    answers: dict[str, str] = Field(default_factory=dict)


class AssessmentResult(BaseModel):
    attempt_id: str
    quiz_id: str
    score: float
    submitted_at: str
