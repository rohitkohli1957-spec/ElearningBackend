from pydantic import BaseModel, Field


class EnrollmentResponse(BaseModel):
    enrollment_id: str
    course_id: str
    status: str
    enrolled_at: str
    progress_percent: float = 0
    completed_lessons: int = 0
    total_lessons: int = 0
    current_lesson_id: str | None = None


class ProgressUpdateRequest(BaseModel):
    client_event_id: str
    client_version: int = Field(ge=1)
    position_seconds: int = Field(default=0, ge=0)
    percent_complete: float = Field(default=0, ge=0, le=100)
    is_complete: bool = False
