from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="Elearning API",
    summary="Backend API for the Learnerly learning app.",
    description="Course catalogue API. Interactive API docs are published at `/docs`.",
    version="0.2.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)


class Lesson(BaseModel):
    id: str
    title: str
    video_id: str
    duration: str
    description: str = ""


class Course(BaseModel):
    id: str = Field(description="Stable course identifier")
    title: str
    subtitle: str
    category: str
    level: str
    color: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    lessons: list[Lesson]
    attribution: str = ""


COURSES = [
    Course(
        id="ai",
        title="Generative AI Foundations",
        subtitle="Understand modern AI and where to use it.",
        category="Artificial Intelligence",
        level="Beginner",
        color="#6853E8",
        lessons=[
            Lesson(id="ai-1", title="Welcome to the course", video_id="YOJBJtIdovU", duration="10 min", description="Sample video: Big Buck Bunny by the Blender Foundation, licensed under CC BY 3.0."),
            Lesson(id="ai-2", title="Understanding the video player", video_id="YOJBJtIdovU", duration="8 min"),
            Lesson(id="ai-3", title="Your learning checklist", video_id="YOJBJtIdovU", duration="6 min"),
        ],
        attribution="Big Buck Bunny © Blender Foundation, CC BY 3.0. www.bigbuckbunny.org",
    ),
    Course(
        id="java",
        title="Java & Microservices",
        subtitle="Build reliable services and distributed systems.",
        category="Software Development",
        level="Intermediate",
        color="#147D9B",
        lessons=[
            Lesson(id="java-1", title="Microservices introduction", video_id="YOJBJtIdovU", duration="12 min"),
            Lesson(id="java-2", title="Service boundaries", video_id="YOJBJtIdovU", duration="15 min"),
        ],
    ),
    Course(
        id="aws",
        title="AWS Cloud Essentials",
        subtitle="Learn cloud concepts and architecture basics.",
        category="Cloud & DevOps",
        level="Beginner",
        color="#E58A24",
        lessons=[
            Lesson(id="aws-1", title="Cloud computing basics", video_id="YOJBJtIdovU", duration="11 min"),
            Lesson(id="aws-2", title="Building blocks of AWS", video_id="YOJBJtIdovU", duration="14 min"),
        ],
    ),
    Course(
        id="python",
        title="Python for Data Work",
        subtitle="Start working with data using Python.",
        category="Data Science",
        level="Beginner",
        color="#16866C",
        lessons=[
            Lesson(id="py-1", title="Python learning starter", video_id="YOJBJtIdovU", duration="9 min"),
            Lesson(id="py-2", title="Working with data", video_id="YOJBJtIdovU", duration="13 min"),
        ],
    ),
]


@app.get("/health", tags=["System"], summary="Check API health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "elearning-backend", "version": app.version}


@app.get(
    "/api/v1/courses",
    response_model=list[Course],
    tags=["Courses"],
    summary="List available courses with lessons",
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
