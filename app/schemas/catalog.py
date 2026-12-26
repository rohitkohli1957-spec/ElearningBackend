from pydantic import BaseModel, Field


class LessonResponse(BaseModel):
    id: str
    title: str
    video_id: str | None = None
    duration: str
    description: str = ""
    content_type: str
    is_preview: bool = False


class CourseResponse(BaseModel):
    id: str = Field(description="Stable course identifier")
    title: str
    subtitle: str
    description: str
    category: str
    level: str
    language: str
    thumbnail_url: str
    lessons: list[LessonResponse]
    skills: list[str] = []
    learning_outcomes: list[str] = []


class CategoryResponse(BaseModel):
    id: str
    name: str
    course_count: int = 0
