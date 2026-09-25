import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from src.core.config import get_settings
from src.core.errors import register_error_handlers
from src.core.health import router as health_router
from src.core.logging import setup_logging
from src.core.schemas import ErrorResponse
from src.modules.auth.router import router as auth_router

setup_logging()

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="RistoApp API",
        version="1.0.0",
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None if settings.is_production else "/redoc",
        openapi_url=None if settings.is_production else "/openapi.json",
        responses={
            422: {"model": ErrorResponse, "description": "Validation Error"},
            500: {"model": ErrorResponse, "description": "Internal Server Error"},
        },
    )

    # With credentials allowed, origins must be explicit (never "*")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_error_handlers(app)

    # Auth responses carry tokens: never cache them, errors included (Spec 08 §6)
    @app.middleware("http")
    async def no_store_auth_responses(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/v1/auth"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(health_router)
    app.include_router(auth_router)

    return app


app = create_app()


def main():
    logger.info("Starting the RistoApp backend application...")


if __name__ == "__main__":
    main()
