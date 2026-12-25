from pydantic import BaseModel, Field


class ReviewRequest(BaseModel):
    rating: int = Field(ge=1, le=5)
    review_text: str = ""


class ReviewResponse(ReviewRequest):
    review_id: str
    status: str
    created_at: str


class RatingSummary(BaseModel):
    average: float
    count: int


class BookmarkResponse(BaseModel):
    course_id: str
    bookmarked: bool
