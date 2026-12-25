from pydantic import BaseModel


class GoalRequest(BaseModel):
    goal_type: str
    title: str
    description: str = ""
    target_date: str | None = None


class GoalResponse(GoalRequest):
    goal_id: str
    status: str


class CareerPathResponse(BaseModel):
    career_path_id: str
    title: str
    description: str
    course_ids: list[str]
