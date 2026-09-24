from fastapi import FastAPI
import uvicorn

import logging
from src.core.logging import setup_logging
from src.core.errors import register_error_handlers
from src.core.schemas import ErrorResponse

setup_logging()

logger = logging.getLogger(__name__)

app = FastAPI(
    title="RistoApp Backend",
    version="1.0.0",
    responses={
        422: {"model": ErrorResponse, "description": "Validation Error"},
        500: {"model": ErrorResponse, "description": "Internal Server Error"},
    },
)

register_error_handlers(app)

def main():
    logger.info("Starting the RistoApp backend application...")

if __name__ == "__main__":
    main()
