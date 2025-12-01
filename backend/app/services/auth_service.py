"""
Authentication Service
Business logic for user authentication and authorization
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.models.user import User, UserRole, UserStatus
from app.core.security import verify_password, get_password_hash, create_access_token, create_refresh_token, decode_token, validate_token_type
from app.core.exceptions import AuthenticationError, ValidationError, ResourceNotFoundError
from app.config import settings

logger = logging.getLogger(__name__)


class AuthService:
    """Authentication service for user management"""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        self.db = db
        self.users_collection = db.users if db is not None else None
    
    async def register_user(
        self,
        username: str,
        email: str,
        full_name: str,
        password: str,
        department: Optional[str] = None,
        phone: Optional[str] = None,
        role: UserRole = UserRole.VIEWER
    ) -> User:
        """Register a new user"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        # Check if username exists
        existing_user = await self.users_collection.find_one({"username": username})
        if existing_user:
            raise ValidationError(f"Username '{username}' already exists")
        
        # Check if email exists
        existing_email = await self.users_collection.find_one({"email": email})
        if existing_email:
            raise ValidationError(f"Email '{email}' already registered")
        
        # Create user
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            hashed_password=get_password_hash(password),
            role=role,
            department=department,
            phone=phone,
            status=UserStatus.ACTIVE,
            password_changed_at=datetime.utcnow()
        )
        
        # Save to database
        result = await self.users_collection.insert_one(user.model_dump_mongo())
        user.id = result.inserted_id
        
        logger.info(f"New user registered: {username} ({email})")
        return user
    
    async def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user with username/email and password"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        # Find user by username or email
        user_data = await self.users_collection.find_one({
            "$or": [
                {"username": username},
                {"email": username}
            ]
        })
        
        if not user_data:
            logger.warning(f"Login attempt with invalid username: {username}")
            return None
        
        user = User(**user_data)
        
        # Check if account is active
        if not user.is_account_active():
            logger.warning(f"Login attempt on inactive account: {username}")
            raise AuthenticationError("Account is not active or locked")
        
        # Verify password
        if not verify_password(password, user.hashed_password):
            # Increment failed login attempts
            await self.users_collection.update_one(
                {"_id": user.id},
                {
                    "$inc": {"failed_login_attempts": 1},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            
            logger.warning(f"Failed login attempt for user: {username}")
            return None
        
        # Reset failed attempts and update last login
        await self.users_collection.update_one(
            {"_id": user.id},
            {
                "$set": {
                    "failed_login_attempts": 0,
                    "last_login": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        logger.info(f"User authenticated successfully: {username}")
        return user
    
    def create_tokens(self, user: User) -> Dict[str, Any]:
        """Create access and refresh tokens for user"""
        token_data = {
            "sub": str(user.id),
            "username": user.username,
            "role": user.role.value
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token({"sub": str(user.id)})
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        try:
            from bson import ObjectId
            user_data = await self.users_collection.find_one({"_id": ObjectId(user_id)})
            if user_data:
                return User(**user_data)
        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
        
        return None
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        user_data = await self.users_collection.find_one({"username": username})
        if user_data:
            return User(**user_data)
        return None
    
    async def change_password(self, user_id: str, current_password: str, new_password: str) -> bool:
        """Change user password"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        user = await self.get_user_by_id(user_id)
        if not user:
            raise ResourceNotFoundError("User not found")
        
        # Verify current password
        if not verify_password(current_password, user.hashed_password):
            raise AuthenticationError("Current password is incorrect")
        
        # Update password
        hashed_new_password = get_password_hash(new_password)
        await self.users_collection.update_one(
            {"_id": user.id},
            {
                "$set": {
                    "hashed_password": hashed_new_password,
                    "password_changed_at": datetime.utcnow(),
                    "must_change_password": False,
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        logger.info(f"Password changed for user: {user.username}")
        return True
    
    async def update_profile(
        self,
        user_id: str,
        full_name: Optional[str] = None,
        department: Optional[str] = None,
        phone: Optional[str] = None,
        avatar_url: Optional[str] = None
    ) -> User:
        """Update user profile"""
        if self.users_collection is None:
            raise ValidationError("Database not available")
        
        user = await self.get_user_by_id(user_id)
        if not user:
            raise ResourceNotFoundError("User not found")
        
        # Prepare update data
        update_data = {"updated_at": datetime.utcnow()}
        if full_name is not None:
            update_data["full_name"] = full_name
        if department is not None:
            update_data["department"] = department
        if phone is not None:
            update_data["phone"] = phone
        if avatar_url is not None:
            update_data["avatar_url"] = avatar_url
        
        # Update in database
        await self.users_collection.update_one(
            {"_id": user.id},
            {"$set": update_data}
        )
        
        # Return updated user
        updated_user = await self.get_user_by_id(user_id)
        logger.info(f"Profile updated for user: {user.username}")
        return updated_user
    
    def verify_token(self, token: str, token_type: str = "access") -> Optional[Dict[str, Any]]:
        """Verify and decode token"""
        payload = decode_token(token)
        if not payload:
            return None
        
        if not validate_token_type(payload, token_type):
            return None
        
        return payload
    
    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Generate new access token from refresh token"""
        payload = self.verify_token(refresh_token, "refresh")
        if not payload:
            raise AuthenticationError("Invalid refresh token")
        
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("Invalid token payload")
        
        user = await self.get_user_by_id(user_id)
        if not user or not user.is_account_active():
            raise AuthenticationError("User not found or inactive")
        
        return self.create_tokens(user)
