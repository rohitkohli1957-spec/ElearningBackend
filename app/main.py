from fastapi import FastAPI

from app.routers.catalog import category_router, router as catalog_router
from app.routers.assessment import router as assessment_router
from app.routers.certification import router as certification_router
from app.routers.community import router as community_router
from app.routers.analytics import router as analytics_router
from app.routers.recommendations import router as recommendations_router
from app.routers.auth import router as auth_router
from app.routers.learning import router as learning_router
from app.routers.goals import router as goals_router
from app.routers.system import router as system_router


def create_app() -> FastAPI:
    application = FastAPI(title="Elearning API", summary="Backend API for the Learnerly learning app.", description="PostgreSQL-backed course catalogue API.", version="0.3.0")
    application.include_router(system_router)
    application.include_router(catalog_router)
    application.include_router(category_router)
    application.include_router(learning_router)
    application.include_router(assessment_router)
    application.include_router(certification_router)
    application.include_router(goals_router)
    application.include_router(community_router)
    application.include_router(analytics_router)
    application.include_router(recommendations_router)
    application.include_router(auth_router)
    return application


app = create_app()
