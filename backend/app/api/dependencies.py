"""
Authentication Dependencies
FastAPI dependencies for authentication and authorization
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.database import get_database
from app.services.auth_service import AuthService
from app.models.user import User, UserRole
from app.core.exceptions import http_401_unauthorized, http_403_forbidden

logger = logging.getLogger(__name__)

# HTTP Bearer token scheme
security = HTTPBearer()


async def get_auth_service(db: AsyncIOMotorDatabase = Depends(get_database)) -> AuthService:
    """Get authentication service instance"""
    return AuthService(db)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> User:
    """
    Get current authenticated user from JWT token
    Raises 401 if token is invalid or user not found
    """
    token = credentials.credentials
    
    # Verify token
    payload = auth_service.verify_token(token, "access")
    if not payload:
        logger.warning("Invalid access token")
        raise http_401_unauthorized("Invalid authentication credentials")
    
    # Get user ID from token
    user_id = payload.get("sub")
    if not user_id:
        logger.warning("Token missing user ID")
        raise http_401_unauthorized("Invalid token payload")
    
    # Get user from database
    user = await auth_service.get_user_by_id(user_id)
    if not user:
        logger.warning(f"User not found for ID: {user_id}")
        raise http_401_unauthorized("User not found")
    
    # Check if user is active
    if not user.is_account_active():
        logger.warning(f"Inactive user attempted access: {user.username}")
        raise http_401_unauthorized("Account is inactive or locked")
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user (alias for get_current_user)"""
    return current_user


def require_role(*required_roles: UserRole):
    """
    Dependency to require specific roles
    Usage: require_role(UserRole.ADMIN, UserRole.SUPER_ADMIN)
    """
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.has_role(*required_roles):
            logger.warning(
                f"User {current_user.username} attempted access requiring roles "
                f"{[r.value for r in required_roles]} but has role {current_user.role.value}"
            )
            raise http_403_forbidden(
                f"This action requires one of the following roles: {', '.join([r.value for r in required_roles])}"
            )
        return current_user
    
    return role_checker


def require_permission(permission: str):
    """
    Dependency to require specific permission
    Usage: require_permission("users.create")
    """
    async def permission_checker(current_user: User = Depends(get_current_user)) -> User:
        if not current_user.has_permission(permission):
            logger.warning(
                f"User {current_user.username} attempted access requiring permission "
                f"'{permission}' but doesn't have it"
            )
            raise http_403_forbidden(f"Permission '{permission}' required")
        return current_user
    
    return permission_checker


# Common role requirements
require_admin = require_role(UserRole.ADMIN, UserRole.SUPER_ADMIN)
require_super_admin = require_role(UserRole.SUPER_ADMIN)
require_analyst = require_role(UserRole.ANALYST, UserRole.ADMIN, UserRole.SUPER_ADMIN)


async def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
    auth_service: AuthService = Depends(get_auth_service)
) -> Optional[User]:
    """
    Get current user if token is provided, otherwise return None
    Used for optional authentication
    """
    if not credentials:
        return None
    
    try:
        token = credentials.credentials
        payload = auth_service.verify_token(token, "access")
        if not payload:
            return None
        
        user_id = payload.get("sub")
        if not user_id:
            return None
        
        user = await auth_service.get_user_by_id(user_id)
        if user and user.is_account_active():
            return user
    except Exception as e:
        logger.debug(f"Optional auth failed: {e}")
    
    return None
