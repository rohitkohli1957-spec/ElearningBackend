from fastapi import APIRouter, Depends, HTTPException

from app.core.database import connection
from app.core.dependencies import current_user_id
from app.repositories.community import create_review, list_bookmarks, list_reviews, rating_summary, set_bookmark
from app.schemas.community import BookmarkResponse, RatingSummary, ReviewRequest, ReviewResponse

router = APIRouter(prefix="/api/v1", tags=["Reviews", "Bookmarks"])


@router.post("/courses/{course_id}/reviews", response_model=ReviewResponse, status_code=201)
def add_review(course_id: str, review: ReviewRequest, user_id: str = Depends(current_user_id)) -> ReviewResponse:
    try:
        with connection() as conn:
            with conn.cursor() as cursor:
                row = create_review(cursor, user_id, course_id, review.rating, review.review_text)
    except ValueError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return ReviewResponse(review_id=str(row[0]), rating=row[1], review_text=row[2], status=row[3], created_at=row[4].isoformat())


@router.get("/courses/{course_id}/reviews", response_model=list[ReviewResponse])
def get_reviews(course_id: str) -> list[ReviewResponse]:
    with connection() as conn:
        rows = list_reviews(conn.cursor(), course_id)
    return [ReviewResponse(review_id=str(row[0]), rating=row[1], review_text=row[2], status=row[3], created_at=row[4].isoformat()) for row in rows]


@router.get("/courses/{course_id}/reviews/summary", response_model=RatingSummary)
def get_rating_summary(course_id: str) -> RatingSummary:
    with connection() as conn:
        average, count = rating_summary(conn.cursor(), course_id)
    return RatingSummary(average=float(average), count=count)


@router.post("/courses/{course_id}/bookmark", response_model=BookmarkResponse)
def bookmark(course_id: str, user_id: str = Depends(current_user_id)) -> BookmarkResponse:
    with connection() as conn:
        set_bookmark(conn.cursor(), user_id, course_id, True)
    return BookmarkResponse(course_id=course_id, bookmarked=True)


@router.delete("/courses/{course_id}/bookmark", response_model=BookmarkResponse)
def remove_bookmark(course_id: str, user_id: str = Depends(current_user_id)) -> BookmarkResponse:
    with connection() as conn:
        set_bookmark(conn.cursor(), user_id, course_id, False)
    return BookmarkResponse(course_id=course_id, bookmarked=False)


@router.get("/me/bookmarks", response_model=list[str])
def get_bookmarks(user_id: str = Depends(current_user_id)) -> list[str]:
    with connection() as conn:
        return list_bookmarks(conn.cursor(), user_id)
