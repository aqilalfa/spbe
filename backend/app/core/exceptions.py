"""
Custom Exceptions
"""

from fastapi import HTTPException, status


class BaseAPIException(Exception):
    """Base exception for all API errors"""
    def __init__(
        self, 
        message: str, 
        status_code: int = 500,
        error_code: str = "API_ERROR",
        detail: str = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.detail = detail
        super().__init__(self.message)


class YeLLMeException(BaseAPIException):
    """Base exception for YeLLMe application"""
    pass


class AuthenticationError(BaseAPIException):
    """Authentication related errors"""
    def __init__(self, message: str = "Authentication failed", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code="AUTHENTICATION_ERROR",
            detail=detail
        )


class AuthorizationError(BaseAPIException):
    """Authorization related errors"""
    def __init__(self, message: str = "Access denied", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            error_code="AUTHORIZATION_ERROR",
            detail=detail
        )


class DatabaseError(BaseAPIException):
    """Database related errors"""
    def __init__(self, message: str = "Database error", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="DATABASE_ERROR",
            detail=detail
        )


class ValidationError(BaseAPIException):
    """Validation related errors"""
    def __init__(self, message: str = "Validation failed", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="VALIDATION_ERROR",
            detail=detail
        )


class ResourceNotFoundError(BaseAPIException):
    """Resource not found errors"""
    def __init__(self, message: str = "Resource not found", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
            detail=detail
        )


class ResourceAlreadyExistsError(BaseAPIException):
    """Resource already exists errors"""
    def __init__(self, message: str = "Resource already exists", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            error_code="ALREADY_EXISTS",
            detail=detail
        )


class ModelError(BaseAPIException):
    """LLM Model related errors"""
    def __init__(self, message: str = "Model error", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="MODEL_ERROR",
            detail=detail
        )


class RAGError(BaseAPIException):
    """RAG system related errors"""
    def __init__(self, message: str = "RAG error", detail: str = None):
        super().__init__(
            message=message,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="RAG_ERROR",
            detail=detail
        )


# HTTP Exception helpers
def http_401_unauthorized(detail: str = "Unauthorized"):
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def http_403_forbidden(detail: str = "Forbidden"):
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=detail,
    )


def http_404_not_found(detail: str = "Not found"):
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=detail,
    )


def http_422_validation_error(detail: str = "Validation error"):
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=detail,
    )


def http_500_internal_error(detail: str = "Internal server error"):
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=detail,
    )
