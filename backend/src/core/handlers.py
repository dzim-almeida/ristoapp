from fastapi import Request
from fastapi.responses import JSONResponse
from core.exceptions import AppException


async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.error_code,
            "message": exc.message,
            "path": request.url.path
        }
    )