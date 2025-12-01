"""
Rate Limiting Middleware
Protect API from abuse with rate limiting
"""

from fastapi import Request, HTTPException, status
from typing import Dict, Optional
import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class RateLimiter:
    """In-memory rate limiter (use Redis in production)"""
    
    def __init__(self, requests_per_minute: int = 60):
        self.requests_per_minute = requests_per_minute
        self.window_size = 60  # 1 minute in seconds
        # Storage: {client_id: [(timestamp, count), ...]}
        self.storage: Dict[str, list] = defaultdict(list)
        self.last_cleanup = time.time()
        self.cleanup_interval = 300  # Cleanup every 5 minutes
    
    def _cleanup_old_entries(self):
        """Remove expired entries"""
        if time.time() - self.last_cleanup < self.cleanup_interval:
            return
        
        current_time = time.time()
        cutoff = current_time - self.window_size
        
        for client_id in list(self.storage.keys()):
            self.storage[client_id] = [
                (ts, count) for ts, count in self.storage[client_id]
                if ts > cutoff
            ]
            if not self.storage[client_id]:
                del self.storage[client_id]
        
        self.last_cleanup = current_time
    
    def is_allowed(self, client_id: str) -> tuple[bool, Dict[str, int]]:
        """
        Check if request is allowed
        Returns: (allowed, metadata)
        """
        self._cleanup_old_entries()
        
        current_time = time.time()
        cutoff = current_time - self.window_size
        
        # Get requests in current window
        client_requests = self.storage[client_id]
        recent_requests = [ts for ts, _ in client_requests if ts > cutoff]
        
        request_count = len(recent_requests)
        
        # Calculate reset time
        if recent_requests:
            oldest_request = min(recent_requests)
            reset_time = int(oldest_request + self.window_size)
        else:
            reset_time = int(current_time + self.window_size)
        
        metadata = {
            "limit": self.requests_per_minute,
            "remaining": max(0, self.requests_per_minute - request_count),
            "reset": reset_time,
            "current": request_count
        }
        
        # Check if allowed
        if request_count >= self.requests_per_minute:
            logger.warning(f"Rate limit exceeded for client: {client_id}")
            return False, metadata
        
        # Record request
        self.storage[client_id].append((current_time, request_count + 1))
        metadata["remaining"] -= 1
        
        return True, metadata
    
    def get_client_id(self, request: Request) -> str:
        """Extract client identifier from request"""
        # Try to get user ID from auth
        if hasattr(request.state, "user"):
            return f"user:{request.state.user.id}"
        
        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return f"ip:{forwarded.split(',')[0].strip()}"
        
        client_host = request.client.host if request.client else "unknown"
        return f"ip:{client_host}"


# Global rate limiter instance
rate_limiter = RateLimiter(requests_per_minute=60)


async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware"""
    # Skip rate limiting for health check
    if request.url.path in ["/health", "/api/health", "/metrics"]:
        return await call_next(request)
    
    client_id = rate_limiter.get_client_id(request)
    allowed, metadata = rate_limiter.is_allowed(client_id)
    
    # Add rate limit headers to response
    response = None
    if allowed:
        response = await call_next(request)
    else:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "success": False,
                "message": "Rate limit exceeded",
                "errors": [{
                    "code": "RATE_LIMIT_EXCEEDED",
                    "message": f"Too many requests. Limit: {metadata['limit']} per minute"
                }],
                "meta": {
                    "retry_after": metadata["reset"] - int(time.time()),
                    "limit": metadata["limit"],
                    "reset": metadata["reset"]
                }
            }
        )
    
    # Add rate limit headers
    response.headers["X-RateLimit-Limit"] = str(metadata["limit"])
    response.headers["X-RateLimit-Remaining"] = str(metadata["remaining"])
    response.headers["X-RateLimit-Reset"] = str(metadata["reset"])
    
    return response
