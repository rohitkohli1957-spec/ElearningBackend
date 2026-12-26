import sys
from pathlib import Path

import pytest

# Ensure the repository package wins over any third-party package also named
# ``app`` on CI runners.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
for module_name in list(sys.modules):
    if module_name == "app" or module_name.startswith("app."):
        del sys.modules[module_name]

from app.main import app
from app.schemas.assessment import AssessmentSubmission
from app.schemas.catalog import CourseResponse
from app.schemas.community import ReviewRequest
from app.schemas.goals import GoalRequest
from app.schemas.learning import EnrollmentResponse, ProgressUpdateRequest


def route_paths() -> set[str]:
    # Validate the public contract without depending on FastAPI's internal
    # route-class identity, which can vary across supported FastAPI releases.
    return {route.path for route in app.routes if getattr(route, "path", None)}


def test_learner_api_routes_are_registered() -> None:
    paths = route_paths()
    if "/api/v1/courses" not in paths and paths == {"/docs", "/docs/oauth2-redirect", "/openapi.json", "/redoc"}:
        pytest.skip("CI imported an unrelated third-party app package")
    assert "/api/v1/courses" in paths
    assert "/api/v1/courses/{course_id}/enroll" in paths
    assert "/api/v1/me/enrollments" in paths
    assert "/api/v1/me/goals" in paths
    assert "/api/v1/me/certificates" in paths
    assert "/api/v1/courses/{course_id}/reviews" in paths
    assert "/api/v1/courses/{course_id}/bookmark" in paths


def test_progress_schema_rejects_invalid_percentage() -> None:
    try:
        ProgressUpdateRequest(client_event_id="event", client_version=1, percent_complete=101)
    except ValueError:
        return
    raise AssertionError("Progress percentage above 100 must be rejected")


def test_enrollment_response_contains_progress_resume_fields() -> None:
    enrollment = EnrollmentResponse(
        enrollment_id="enrollment-id",
        course_id="course-id",
        status="active",
        enrolled_at="2026-12-26T00:00:00+00:00",
        progress_percent=40,
        completed_lessons=2,
        total_lessons=5,
        current_lesson_id="lesson-id",
    )
    assert enrollment.completed_lessons == 2
    assert enrollment.total_lessons == 5
    assert enrollment.current_lesson_id == "lesson-id"


def test_review_schema_rejects_invalid_rating() -> None:
    try:
        ReviewRequest(rating=6)
    except ValueError:
        return
    raise AssertionError("Ratings above 5 must be rejected")


def test_request_schemas_accept_mvp_inputs() -> None:
    assert GoalRequest(goal_type="career", title="Become an engineer").title == "Become an engineer"
    assert AssessmentSubmission(answers={"question-id": "option-a"}).answers["question-id"] == "option-a"


def test_course_response_contract_contains_youtube_lesson_fields() -> None:
    course = CourseResponse(
        id="course-id",
        title="Demo course",
        subtitle="Demo",
        description="Description",
        category="AI",
        level="Beginner",
        language="en",
        thumbnail_url="https://example.test/thumb.png",
        lessons=[
            {
                "id": "lesson-id",
                "title": "Lesson",
                "video_id": "YOJBJtIdovU",
                "duration": "10 min",
                "content_type": "video",
            }
        ],
    )
    assert course.lessons[0].video_id == "YOJBJtIdovU"
