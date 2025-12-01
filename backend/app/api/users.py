"""
User API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from app.api.dependencies import get_current_user
from app.models import User
from app.database import Database
from datetime import datetime
from typing import Dict, Any

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/stats")
async def get_user_stats(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Get statistics for current user
    
    Returns:
    - total_conversations: Number of conversations created by user
    - total_documents: Number of documents uploaded by user
    - total_queries: Total messages sent by user across all conversations
    - active_model: Currently active AI model
    - account_created: Account creation date
    - last_activity: Last activity timestamp
    """
    try:
        import logging
        logger = logging.getLogger(__name__)
        
        db = Database.get_db()
        
        logger.info(f"Fetching stats for user: {current_user.id} (username: {current_user.username})")
        
        # Get conversations count
        conversations_count = await db.conversations.count_documents({
            "user_id": current_user.id
        })
        logger.info(f"Conversations count: {conversations_count}")
        
        # Get documents count
        documents_count = await db.documents.count_documents({
            "user_id": current_user.id
        })
        logger.info(f"Documents count: {documents_count}")
        
        # Get total queries (messages with role='user')
        pipeline = [
            {"$match": {"user_id": current_user.id}},
            {"$project": {
                "message_count": {"$size": {"$ifNull": ["$messages", []]}}
            }},
            {"$group": {
                "_id": None,
                "total": {"$sum": "$message_count"}
            }}
        ]
        
        query_result = await db.conversations.aggregate(pipeline).to_list(1)
        total_queries = query_result[0]["total"] if query_result else 0
        
        # Get active model from environment or use default
        import os
        active_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        
        # Map model ID to friendly name
        model_names = {
            "llama-3.3-70b-versatile": "LLaMA 3.3 70B",
            "llama-3.1-8b-instant": "LLaMA 3.1 8B",
            "meta-llama/llama-4-maverick-17b-128e-instruct": "LLaMA 4 Maverick 17B",
            "meta-llama/llama-guard-4-12b": "LLaMA Guard 4 12B",
            "groq/compound": "Groq Compound"
        }
        
        active_model_name = model_names.get(active_model, active_model)
        
        # Get last activity (most recent conversation update)
        last_conversation = await db.conversations.find_one(
            {"user_id": current_user.id},
            sort=[("updated_at", -1)]
        )
        
        last_activity = last_conversation.get("updated_at") if last_conversation else current_user.created_at
        
        return {
            "success": True,
            "data": {
                "total_conversations": conversations_count,
                "total_documents": documents_count,
                "total_queries": total_queries,
                "active_model": active_model_name,
                "account_created": current_user.created_at.isoformat() if hasattr(current_user.created_at, 'isoformat') else str(current_user.created_at),
                "last_activity": last_activity.isoformat() if hasattr(last_activity, 'isoformat') else str(last_activity)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get user statistics: {str(e)}")


@router.get("/activity")
async def get_user_activity(
    limit: int = 5,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get recent user activity
    
    Returns recent conversations and documents
    """
    try:
        db = Database.get_db()
        
        # Get recent conversations
        recent_conversations = await db.conversations.find(
            {"user_id": current_user.id},
            {"title": 1, "created_at": 1, "updated_at": 1, "message_count": 1}
        ).sort("updated_at", -1).limit(limit).to_list(limit)
        
        # Get recent documents
        recent_documents = await db.documents.find(
            {"user_id": current_user.id},
            {"filename": 1, "title": 1, "created_at": 1}
        ).sort("created_at", -1).limit(limit).to_list(limit)
        
        # Format data
        conversations = []
        for conv in recent_conversations:
            conversations.append({
                "id": str(conv["_id"]),
                "title": conv.get("title", "Untitled"),
                "created_at": conv["created_at"].isoformat() if hasattr(conv["created_at"], 'isoformat') else str(conv["created_at"]),
                "updated_at": conv["updated_at"].isoformat() if hasattr(conv["updated_at"], 'isoformat') else str(conv["updated_at"]),
                "message_count": conv.get("message_count", 0)
            })
        
        documents = []
        for doc in recent_documents:
            documents.append({
                "id": str(doc["_id"]),
                "title": doc.get("title") or doc.get("filename", "Untitled"),
                "filename": doc.get("filename", ""),
                "created_at": doc["created_at"].isoformat() if hasattr(doc["created_at"], 'isoformat') else str(doc["created_at"])
            })
        
        return {
            "success": True,
            "data": {
                "recent_conversations": conversations,
                "recent_documents": documents
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get user activity: {str(e)}")
