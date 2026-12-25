from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="Elearning API",
    summary="Backend API for the Learnerly learning app.",
    description="Browse courses and check the service status. Interactive API docs are published at `/docs`.",
    version="0.1.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)


class Course(BaseModel):
    id: str = Field(description="Stable course identifier")
    title: str
    description: str
    instructor: str
    lessons_count: int = Field(ge=0)


COURSES = [
    Course(
        id="python-foundations",
        title="Python Foundations",
        description="Learn Python fundamentals through short lessons and practice.",
        instructor="Learnerly",
        lessons_count=12,
    ),
    Course(
        id="web-development-basics",
        title="Web Development Basics",
        description="An introduction to the building blocks of the web.",
        instructor="Learnerly",
        lessons_count=10,
    ),
]


@app.get("/health", tags=["System"], summary="Check API health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "elearning-backend", "version": app.version}


@app.get(
    "/api/v1/courses",
    response_model=list[Course],
    tags=["Courses"],
    summary="List available courses",
)
def list_courses() -> list[Course]:
    return COURSES


@app.get(
    "/api/v1/courses/{course_id}",
    response_model=Course,
    tags=["Courses"],
    summary="Get a course by ID",
    responses={404: {"description": "Course not found"}},
)
def get_course(course_id: str) -> Course:
    for course in COURSES:
        if course.id == course_id:
            return course
    raise HTTPException(status_code=404, detail="Course not found")
