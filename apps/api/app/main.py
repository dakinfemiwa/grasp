import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.ratelimit import BodyLimitMiddleware
from app.retention import daily


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        task = asyncio.create_task(daily()) if settings.retention_delete_enabled else None
        yield
        if task:
            task.cancel()

    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

    register_error_handlers(app)
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_request_body_bytes)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/health", tags=["health"])
    def liveness() -> dict[str, str]:
        """Process liveness only (used by Render); /api/v1/health also checks the database."""
        return {"status": "ok"}

    app.include_router(api_router)
    return app


app = create_app()
