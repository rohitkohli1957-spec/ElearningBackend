from pydantic import BaseModel


class CourseAnalyticsResponse(BaseModel):
    course_id: str
    views: int
    enrollments: int
    completions: int
    certificates_issued: int
    average_rating: float | None
