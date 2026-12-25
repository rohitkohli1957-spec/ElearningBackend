from fastapi import APIRouter, Header, HTTPException

from app.core.database import connection
from app.repositories.goals import create_goal, goal_courses, list_career_paths, list_goals
from app.schemas.goals import CareerPathResponse, GoalRequest, GoalResponse

router = APIRouter(prefix="/api/v1", tags=["Goals"])


def learner_id(value: str | None) -> str:
    if not value:
        raise HTTPException(status_code=401, detail="X-Learner-Id header is required")
    return value


def goal_response(row: tuple) -> GoalResponse:
    return GoalResponse(goal_id=str(row[0]), goal_type=row[1], title=row[2], description=row[3], target_date=row[4].isoformat() if row[4] else None, status=row[5])


@router.get("/me/goals", response_model=list[GoalResponse])
def get_goals(x_learner_id: str | None = Header(default=None)) -> list[GoalResponse]:
    with connection() as conn:
        with conn.cursor() as cursor:
            return [goal_response(row) for row in list_goals(cursor, learner_id(x_learner_id))]


@router.post("/me/goals", response_model=GoalResponse, status_code=201)
def add_goal(goal: GoalRequest, x_learner_id: str | None = Header(default=None)) -> GoalResponse:
    with connection() as conn:
        with conn.cursor() as cursor:
            return goal_response(create_goal(cursor, learner_id(x_learner_id), goal))


@router.get("/me/goals/{goal_id}/courses", response_model=list[str])
def get_goal_courses(goal_id: str, x_learner_id: str | None = Header(default=None)) -> list[str]:
    with connection() as conn:
        courses = goal_courses(conn.cursor(), learner_id(x_learner_id), goal_id)
    if courses is None:
        raise HTTPException(status_code=404, detail="Goal not found")
    return courses


@router.get("/career-paths", response_model=list[CareerPathResponse])
def get_career_paths() -> list[CareerPathResponse]:
    with connection() as conn:
        with conn.cursor() as cursor:
            return [CareerPathResponse(career_path_id=str(row[0]), title=row[1], description=row[2], course_ids=[str(course_id) for course_id in row[3]]) for row in list_career_paths(cursor)]
