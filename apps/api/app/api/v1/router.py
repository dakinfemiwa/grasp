from fastapi import APIRouter

from app.api.v1.diagnosis import router as diagnosis_router
from app.api.v1.health import router as health_router
from app.api.v1.objectives import router as objectives_router
from app.api.v1.practice import router as practice_router
from app.api.v1.topics import router as topics_router
from app.api.v1.users import router as users_router
from app.api.v1.workings import router as workings_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(users_router)
api_router.include_router(topics_router)
api_router.include_router(objectives_router)
api_router.include_router(practice_router)
api_router.include_router(workings_router)
api_router.include_router(diagnosis_router)
