from fastapi import APIRouter

api_router = APIRouter()

# Import and include routers
from app.api.v1.endpoints import auth, users, projects, templates, generations

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(templates.router, prefix="/templates", tags=["Templates"])
api_router.include_router(generations.router, prefix="/generations", tags=["Generations"])