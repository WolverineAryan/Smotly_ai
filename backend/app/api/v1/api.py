from fastapi import APIRouter

api_router = APIRouter()

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.users import router as users_router
from app.api.v1.endpoints.projects import router as projects_router
from app.api.v1.endpoints.templates import router as templates_router
from app.api.v1.endpoints.generations import router as generations_router

api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(users_router, prefix="/users", tags=["Users"])
api_router.include_router(projects_router, prefix="/projects", tags=["Projects"])
api_router.include_router(templates_router, prefix="/templates", tags=["Templates"])
api_router.include_router(generations_router, prefix="/generations", tags=["Generations"])