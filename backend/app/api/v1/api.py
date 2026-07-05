from fastapi import APIRouter
from app.api.v1.endpoints import auth, projects, templates, generations

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(templates.router, prefix="/templates", tags=["templates"])
api_router.include_router(generations.router, prefix="/generations", tags=["generations"])
