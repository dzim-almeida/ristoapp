from fastapi import FastAPI
import uvicorn

import logging
from core.exceptions import AppException
from core.handlers import app_exception_handler
from core.logging import setup_logging
from modules.auth.router import router as auth_router

setup_logging()

logger = logging.getLogger(__name__)

app = FastAPI(title="RistoApp Backend", version="1.0.0")

def main():
    logger.info("Starting the RistoApp backend application...")
    
if __name__ == "__main__":
    main()

app.add_exception_handler(AppException, app_exception_handler)

app.include_router(auth_router)