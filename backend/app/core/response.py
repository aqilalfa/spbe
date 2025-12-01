"""
Standardized API Response Models
Consistent response structure across all endpoints
"""

from typing import Any, Optional, Dict, List
from pydantic import BaseModel, Field
from datetime import datetime


class APIResponse(BaseModel):
    """Standard API response wrapper"""
    success: bool = Field(..., description="Request success status")
    message: str = Field(..., description="Human-readable message")
    data: Optional[Any] = Field(default=None, description="Response data")
    errors: Optional[List[Dict[str, Any]]] = Field(default=None, description="Error details")
    meta: Optional[Dict[str, Any]] = Field(default=None, description="Additional metadata")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Operation completed successfully",
                "data": {"id": "123", "name": "Example"},
                "meta": {"page": 1, "total": 100},
                "timestamp": "2025-10-23T10:00:00Z"
            }
        }


class SuccessResponse(APIResponse):
    """Success response"""
    success: bool = True
    
    def __init__(self, message: str = "Success", data: Any = None, meta: Optional[Dict[str, Any]] = None, **kwargs):
        super().__init__(
            success=True,
            message=message,
            data=data,
            meta=meta,
            **kwargs
        )


class ErrorResponse(APIResponse):
    """Error response"""
    success: bool = False
    data: None = None
    
    def __init__(
        self, 
        message: str = "An error occurred", 
        errors: Optional[List[Dict[str, Any]]] = None,
        meta: Optional[Dict[str, Any]] = None,
        **kwargs
    ):
        super().__init__(
            success=False,
            message=message,
            data=None,
            errors=errors,
            meta=meta,
            **kwargs
        )


class PaginatedResponse(SuccessResponse):
    """Paginated response"""
    
    def __init__(
        self,
        data: List[Any],
        page: int,
        page_size: int,
        total: int,
        message: str = "Data retrieved successfully",
        **kwargs
    ):
        meta = {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size,
            "has_next": page * page_size < total,
            "has_previous": page > 1
        }
        super().__init__(
            message=message,
            data=data,
            meta=meta,
            **kwargs
        )


class ValidationErrorResponse(ErrorResponse):
    """Validation error response"""
    
    def __init__(self, errors: List[Dict[str, Any]], message: str = "Validation failed", **kwargs):
        super().__init__(
            message=message,
            errors=errors,
            meta={"error_type": "validation"},
            **kwargs
        )


# Helper functions
def success_response(
    message: str = "Success",
    data: Any = None,
    meta: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create success response dict"""
    return SuccessResponse(message=message, data=data, meta=meta).model_dump()


def error_response(
    message: str = "An error occurred",
    errors: Optional[List[Dict[str, Any]]] = None,
    meta: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Create error response dict"""
    return ErrorResponse(message=message, errors=errors, meta=meta).model_dump()


def paginated_response(
    data: List[Any],
    page: int,
    page_size: int,
    total: int,
    message: str = "Data retrieved successfully"
) -> Dict[str, Any]:
    """Create paginated response dict"""
    return PaginatedResponse(
        data=data,
        page=page,
        page_size=page_size,
        total=total,
        message=message
    ).model_dump()
