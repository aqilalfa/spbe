"""
Global Exception Handlers
Centralized error handling for all API exceptions
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
import logging
from typing import Union

from app.core.exceptions import (
    BaseAPIException,
    AuthenticationError,
    AuthorizationError,
    ValidationError as CustomValidationError,
    ResourceNotFoundError,
    ResourceAlreadyExistsError,
    DatabaseError
)

logger = logging.getLogger(__name__)


async def base_exception_handler(request: Request, exc: BaseAPIException) -> JSONResponse:
    """Handle custom API exceptions"""
    logger.error(f"API Exception: {exc.message} - Path: {request.url.path}", exc_info=True)
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "message": exc.message,
            "errors": [{
                "code": exc.error_code,
                "message": exc.message,
                "detail": exc.detail
            }],
            "meta": {
                "error_type": exc.__class__.__name__,
                "path": str(request.url.path)
            }
        }
    )


async def validation_exception_handler(
    request: Request,
    exc: Union[RequestValidationError, ValidationError]
) -> JSONResponse:
    """Handle Pydantic validation errors"""
    errors = []
    
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(loc) for loc in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    logger.warning(f"Validation error: {errors} - Path: {request.url.path}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Validation failed",
            "errors": errors,
            "meta": {
                "error_type": "ValidationError",
                "path": str(request.url.path)
            }
        }
    )


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle HTTPException"""
    from fastapi import HTTPException
    
    if isinstance(exc, HTTPException):
        logger.warning(f"HTTP Exception: {exc.detail} - Status: {exc.status_code} - Path: {request.url.path}")
        
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": str(exc.detail),
                "errors": [{
                    "code": f"HTTP_{exc.status_code}",
                    "message": str(exc.detail)
                }],
                "meta": {
                    "error_type": "HTTPException",
                    "path": str(request.url.path)
                }
            }
        )
    
    # Should not reach here
    return await general_exception_handler(request, exc)


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle all uncaught exceptions"""
    logger.error(f"Unhandled exception: {str(exc)} - Path: {request.url.path}", exc_info=True)
    
    # Don't expose internal errors in production
    from app.config import settings
    
    if settings.DEBUG:
        error_detail = str(exc)
        error_type = exc.__class__.__name__
    else:
        error_detail = "An internal server error occurred"
        error_type = "InternalServerError"
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "Internal server error",
            "errors": [{
                "code": "INTERNAL_SERVER_ERROR",
                "message": error_detail
            }],
            "meta": {
                "error_type": error_type,
                "path": str(request.url.path)
            }
        }
    )


def register_exception_handlers(app):
    """Register all exception handlers to FastAPI app"""
    from fastapi import HTTPException
    
    # Custom exceptions
    app.add_exception_handler(BaseAPIException, base_exception_handler)
    app.add_exception_handler(AuthenticationError, base_exception_handler)
    app.add_exception_handler(AuthorizationError, base_exception_handler)
    app.add_exception_handler(CustomValidationError, base_exception_handler)
    app.add_exception_handler(ResourceNotFoundError, base_exception_handler)
    app.add_exception_handler(ResourceAlreadyExistsError, base_exception_handler)
    app.add_exception_handler(DatabaseError, base_exception_handler)
    
    # Pydantic validation
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(ValidationError, validation_exception_handler)
    
    # HTTP exceptions
    app.add_exception_handler(HTTPException, http_exception_handler)
    
    # General exceptions
    app.add_exception_handler(Exception, general_exception_handler)
    
    logger.info("Exception handlers registered")
