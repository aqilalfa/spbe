"""
Authentication API Routes
Endpoints for user authentication and authorization
"""

from fastapi import APIRouter, Depends, status, HTTPException
from typing import Dict, Any
import logging

from app.api.schemas import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenRefreshRequest,
    ChangePasswordRequest,
    UpdateProfileRequest,
    LoginResponse,
    UserResponse,
    TokenResponse,
    MessageResponse
)
from app.api.dependencies import (
    get_auth_service,
    get_current_user,
    get_current_active_user,
    require_admin
)
from app.services.auth_service import AuthService
from app.models.user import User
from app.core.exceptions import AuthenticationError, ValidationError, ResourceNotFoundError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: UserRegisterRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Register a new user account
    
    - **username**: Unique username (3-50 characters)
    - **email**: Valid email address
    - **full_name**: Full name of the user
    - **password**: Strong password (min 8 chars, includes uppercase, lowercase, digit)
    - **department**: Optional department/division
    - **phone**: Optional phone number
    
    Default role: viewer (can be changed by admin later)
    """
    try:
        user = await auth_service.register_user(
            username=request.username,
            email=request.email,
            full_name=request.full_name,
            password=request.password,
            department=request.department,
            phone=request.phone
        )
        
        return UserResponse(
            id=str(user.id),
            username=user.username,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            status=user.status,
            department=user.department,
            phone=user.phone,
            avatar_url=user.avatar_url,
            last_login=user.last_login,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Registration error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}"
        )


@router.post("/login", response_model=LoginResponse)
async def login(
    request: UserLoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Login with username/email and password
    
    Returns user information and JWT tokens
    
    - **username**: Username or email address
    - **password**: User password
    """
    try:
        # Authenticate user
        user = await auth_service.authenticate_user(request.username, request.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Create tokens
        tokens = auth_service.create_tokens(user)
        
        return LoginResponse(
            user=UserResponse(
                id=str(user.id),
                username=user.username,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                status=user.status,
                department=user.department,
                phone=user.phone,
                avatar_url=user.avatar_url,
                last_login=user.last_login,
                created_at=user.created_at,
                updated_at=user.updated_at
            ),
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"],
            token_type=tokens["token_type"],
            expires_in=tokens["expires_in"]
        )
    
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: TokenRefreshRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Refresh access token using refresh token
    
    - **refresh_token**: Valid refresh token
    """
    try:
        tokens = await auth_service.refresh_access_token(request.refresh_token)
        return TokenResponse(**tokens)
    
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get current authenticated user information
    
    Requires valid JWT access token in Authorization header
    """
    return UserResponse(
        id=str(current_user.id),
        username=current_user.username,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        status=current_user.status,
        department=current_user.department,
        phone=current_user.phone,
        avatar_url=current_user.avatar_url,
        last_login=current_user.last_login,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Change current user's password
    
    - **current_password**: Current password
    - **new_password**: New strong password
    """
    try:
        await auth_service.change_password(
            user_id=str(current_user.id),
            current_password=request.current_password,
            new_password=request.new_password
        )
        
        return MessageResponse(
            success=True,
            message="Password changed successfully"
        )
    
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Change password error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Password change failed"
        )


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_active_user),
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    Update current user's profile
    
    - **full_name**: Updated full name
    - **department**: Updated department
    - **phone**: Updated phone number
    - **avatar_url**: Updated avatar URL
    """
    try:
        updated_user = await auth_service.update_profile(
            user_id=str(current_user.id),
            full_name=request.full_name,
            department=request.department,
            phone=request.phone,
            avatar_url=request.avatar_url
        )
        
        return UserResponse(
            id=str(updated_user.id),
            username=updated_user.username,
            email=updated_user.email,
            full_name=updated_user.full_name,
            role=updated_user.role,
            status=updated_user.status,
            department=updated_user.department,
            phone=updated_user.phone,
            avatar_url=updated_user.avatar_url,
            last_login=updated_user.last_login,
            created_at=updated_user.created_at,
            updated_at=updated_user.updated_at
        )
    
    except ResourceNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Update profile error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Profile update failed"
        )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    current_user: User = Depends(get_current_active_user)
):
    """
    Logout current user
    
    Note: Since we're using stateless JWT, actual logout happens on client side
    by removing the token. This endpoint is for logging purposes.
    """
    logger.info(f"User logged out: {current_user.username}")
    
    return MessageResponse(
        success=True,
        message="Logged out successfully"
    )
