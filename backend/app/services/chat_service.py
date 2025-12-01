"""
Chat Service - Conversation and message management
"""
import logging
import os
import shutil
from datetime import datetime
from typing import List, Dict, Any, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId

from app.models.chat import Conversation, Message
from app.services.rag_service import rag_service
from app.services.guardrails_service import guardrails_service
from app.database import Database

logger = logging.getLogger(__name__)


class ChatService:
    """Service for managing chat conversations and messages"""
    
    def __init__(self):
        self.conversations_collection = "conversations"
        self.messages_collection = "messages"
    
    async def _get_db(self) -> AsyncIOMotorDatabase:
        """Get database instance"""
        return Database.get_db()
    
    # ==================== Conversation Management ====================
    
    async def create_conversation(
        self,
        user_id: str,
        title: str = "New Conversation",
        collection_name: Optional[str] = None,
        rag_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a new conversation
        
        Args:
            user_id: User ID
            title: Conversation title
            collection_name: Vector collection to search
            rag_config: RAG configuration
            
        Returns:
            Created conversation dict
        """
        try:
            db = await self._get_db()
            
            conversation = Conversation(
                user_id=user_id,
                title=title,
                collection_name=collection_name,
                rag_config=rag_config or {
                    "top_k": 5,
                    "similarity_threshold": 0.0,
                    "max_context_messages": 5
                }
            )
            
            # Convert to dict and insert (exclude None _id)
            conv_data = conversation.model_dump_mongo()
            result = await db[self.conversations_collection].insert_one(conv_data)
            
            # Get the inserted document with ID
            inserted_conv = await db[self.conversations_collection].find_one(
                {"_id": result.inserted_id}
            )
            
            # Convert to dict with proper ID
            if inserted_conv:
                inserted_conv["id"] = str(inserted_conv.pop("_id"))
                logger.info(f"Created conversation {inserted_conv['id']} for user {user_id}")
                
                # Few-shot examples removed - should not appear in chat history
                # LLM will learn from consistent prompting instead
                
                return inserted_conv
            else:
                raise ValueError("Failed to retrieve created conversation")
            
        except Exception as e:
            logger.error(f"Error creating conversation: {e}")
            raise
    
    async def get_conversation(
        self,
        conversation_id: str,
        user_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get conversation by ID
        
        Args:
            conversation_id: Conversation ID
            user_id: User ID (for authorization)
            
        Returns:
            Conversation dict or None
        """
        try:
            db = await self._get_db()
            
            conversation = await db[self.conversations_collection].find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            if conversation:
                conversation["id"] = str(conversation.pop("_id"))
                return conversation
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting conversation: {e}")
            raise
    
    async def list_conversations(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 50,
        include_archived: bool = False
    ) -> List[Dict[str, Any]]:
        """
        List user's conversations
        
        Args:
            user_id: User ID
            skip: Number of conversations to skip
            limit: Maximum number to return
            include_archived: Include archived conversations
            
        Returns:
            List of conversation dicts
        """
        try:
            db = await self._get_db()
            
            query = {"user_id": user_id}
            if not include_archived:
                query["is_archived"] = False
            
            cursor = db[self.conversations_collection].find(query)\
                .sort("last_message_at", -1)\
                .skip(skip)\
                .limit(limit)
            
            conversations = []
            async for conv in cursor:
                conv["id"] = str(conv.pop("_id"))
                conversations.append(conv)
            
            return conversations
            
        except Exception as e:
            logger.error(f"Error listing conversations: {e}")
            raise
    
    async def update_conversation(
        self,
        conversation_id: str,
        user_id: str,
        **updates
    ) -> bool:
        """
        Update conversation fields
        
        Args:
            conversation_id: Conversation ID
            user_id: User ID (for authorization)
            **updates: Fields to update
            
        Returns:
            True if updated
        """
        try:
            db = await self._get_db()
            
            updates["updated_at"] = datetime.utcnow()
            
            result = await db[self.conversations_collection].update_one(
                {"_id": ObjectId(conversation_id), "user_id": user_id},
                {"$set": updates}
            )
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error updating conversation: {e}")
            raise
    
    async def delete_conversation(
        self,
        conversation_id: str,
        user_id: str
    ) -> bool:
        """
        Delete conversation and all its messages
        Also deletes attached files from disk
        
        Args:
            conversation_id: Conversation ID
            user_id: User ID (for authorization)
            
        Returns:
            True if deleted
        """
        try:
            db = await self._get_db()
            
            # Get conversation first to delete files
            conversation = await db[self.conversations_collection].find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            if conversation:
                # Delete attached files from disk
                attached_files = conversation.get("attached_files", [])
                for file_data in attached_files:
                    file_path = file_data.get("file_path")
                    if file_path and os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                            logger.info(f"Deleted file: {file_path}")
                        except Exception as e:
                            logger.error(f"Error deleting file {file_path}: {e}")
                
                # Delete temp folder if exists and empty
                temp_dir = f"uploads/temp/{conversation_id}"
                if os.path.exists(temp_dir):
                    try:
                        shutil.rmtree(temp_dir)
                        logger.info(f"Deleted temp folder: {temp_dir}")
                    except Exception as e:
                        logger.error(f"Error deleting temp folder: {e}")
            
            # Delete conversation
            conv_result = await db[self.conversations_collection].delete_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            # Delete all messages
            await db[self.messages_collection].delete_many({
                "conversation_id": conversation_id
            })
            
            logger.info(f"Deleted conversation {conversation_id}")
            return conv_result.deleted_count > 0
            
        except Exception as e:
            logger.error(f"Error deleting conversation: {e}")
            raise
    
    # ==================== Message Management ====================
    
    async def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        sources: List[Dict[str, Any]] = None,
        confidence: float = 0.0,
        tokens_used: int = 0,
        model: Optional[str] = None,
        processing_time: Optional[float] = None
    ) -> Dict[str, Any]:
        """
        Add message to conversation
        
        Args:
            conversation_id: Conversation ID
            role: Message role (user/assistant/system)
            content: Message content
            sources: Source documents (for assistant messages)
            confidence: Confidence score
            tokens_used: Tokens used
            model: Model name
            processing_time: Processing time
            
        Returns:
            Created message dict
        """
        try:
            db = await self._get_db()
            
            message = Message(
                conversation_id=conversation_id,
                role=role,
                content=content,
                sources=sources or [],
                confidence=confidence,
                tokens_used=tokens_used,
                model=model,
                processing_time=processing_time
            )
            
            result = await db[self.messages_collection].insert_one(
                message.model_dump_mongo()
            )
            
            # Update conversation stats
            await db[self.conversations_collection].update_one(
                {"_id": ObjectId(conversation_id)},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"last_message_at": datetime.utcnow()}
                }
            )
            
            message_dict = message.model_dump()
            message_dict["id"] = str(result.inserted_id)
            
            return message_dict
            
        except Exception as e:
            logger.error(f"Error adding message: {e}")
            raise
    
    async def get_messages(
        self,
        conversation_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get messages from conversation
        
        Args:
            conversation_id: Conversation ID
            skip: Number of messages to skip
            limit: Maximum number to return
            
        Returns:
            List of message dicts
        """
        try:
            db = await self._get_db()
            
            cursor = db[self.messages_collection].find({
                "conversation_id": conversation_id
            })\
                .sort("created_at", 1)\
                .skip(skip)\
                .limit(limit)
            
            messages = []
            async for msg in cursor:
                msg["id"] = str(msg.pop("_id"))
                messages.append(msg)
            
            return messages
            
        except Exception as e:
            logger.error(f"Error getting messages: {e}")
            raise
    
    # ==================== RAG Chat ====================
    
    async def chat(
        self,
        conversation_id: str,
        user_id: str,
        query: str
    ) -> Dict[str, Any]:
        """
        Process chat message with RAG
        
        Args:
            conversation_id: Conversation ID
            user_id: User ID (for authorization)
            query: User query
            
        Returns:
            Dict with answer, sources, and metadata
        """
        try:
            # Get conversation
            conversation = await self.get_conversation(conversation_id, user_id)
            if not conversation:
                raise ValueError(f"Conversation {conversation_id} not found")
            
            # ============ INPUT GUARDRAIL (Layer 1) ============
            # Validate query safety before processing
            safety_check = guardrails_service.check_query_safety(query)
            
            if safety_check["action"] == "block":
                logger.warning(f"BLOCKED query from user {user_id} in conversation {conversation_id}")
                logger.warning(f"Violations: {safety_check['violations']}")
                
                # Save user message (for audit trail)
                await self.add_message(
                    conversation_id=conversation_id,
                    role="user",
                    content=query
                )
                
                # Return safe rejection message
                rejection_message = safety_check.get("message", "Maaf, pertanyaan Anda tidak dapat diproses.")
                
                # Save rejection as assistant message
                await self.add_message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=rejection_message,
                    sources=[],
                    confidence=0.0
                )
                
                return {
                    "answer": rejection_message,
                    "sources": [],
                    "confidence": 0.0,
                    "guardrail_blocked": True,
                    "risk_level": safety_check["risk_level"],
                    "processing_time": 0.0
                }
            
            if safety_check["action"] == "warn":
                logger.warning(f"SUSPICIOUS query from user {user_id}: {safety_check['violations']}")
                # Continue processing but log the warning
            
            # Get recent messages for context
            rag_config = conversation.get("rag_config", {})
            max_context = rag_config.get("max_context_messages", 5)
            
            recent_messages = await self.get_messages(
                conversation_id,
                skip=max(0, conversation.get("message_count", 0) - max_context)
            )
            
            # Build conversation history
            history = [
                {"role": msg["role"], "content": msg["content"]}
                for msg in recent_messages
            ]
            
            # Add user message
            user_message = await self.add_message(
                conversation_id=conversation_id,
                role="user",
                content=query
            )
            
            # Auto-adjust top_k when files are attached
            attached_files = conversation.get("attached_files", [])
            has_attached_files = bool(attached_files)
            
            # Increase top_k to 8 when files attached for better context
            base_top_k = rag_config.get("top_k", 5)
            adjusted_top_k = 8 if has_attached_files else base_top_k
            
            if has_attached_files:
                logger.info(f"Auto-adjusted top_k: {base_top_k} -> {adjusted_top_k} (files attached)")
            
            # Generate RAG answer
            rag_result = await rag_service.answer_question(
                query=query,
                collection_name=conversation.get("collection_name"),
                top_k=adjusted_top_k,
                similarity_threshold=rag_config.get("similarity_threshold", 0.0),
                conversation_history=history,
                attached_files=attached_files
            )
            
            # ============ OUTPUT GUARDRAIL (Layer 2) ============
            # Validate response safety before sending to user
            response_safety = guardrails_service.check_response_safety(
                response=rag_result["answer"],
                query=query
            )
            
            if response_safety["action"] == "block":
                logger.error(f"BLOCKED response for user {user_id} in conversation {conversation_id}")
                logger.error(f"Violations: {response_safety['violations']}")
                
                # Replace with safe fallback message
                original_answer = rag_result["answer"]
                rag_result["answer"] = response_safety.get("message", "Maaf, sistem tidak dapat memberikan jawaban yang sesuai.")
                rag_result["guardrail_sanitized"] = True
                rag_result["original_answer_blocked"] = True
                
                logger.error(f"Original answer (BLOCKED): {original_answer[:200]}...")
            
            # Add assistant message
            assistant_message = await self.add_message(
                conversation_id=conversation_id,
                role="assistant",
                content=rag_result["answer"],
                sources=rag_result.get("sources", []),
                confidence=rag_result.get("confidence", 0.0),
                tokens_used=rag_result.get("usage", {}).get("total_tokens", 0),
                model=rag_result.get("model"),
                processing_time=rag_result.get("processing_time")
            )
            
            # Update conversation title if first exchange
            if conversation.get("message_count", 0) == 0:
                title = query[:50] + ("..." if len(query) > 50 else "")
                await self.update_conversation(
                    conversation_id,
                    user_id,
                    title=title
                )
            
            return {
                "conversation_id": conversation_id,
                "user_message": user_message,
                "assistant_message": assistant_message,
                "answer": rag_result["answer"],
                "sources": rag_result.get("sources", []),
                "confidence": rag_result.get("confidence", 0.0),
                "accuracy_percentage": rag_result.get("accuracy_percentage", 0.0),
                "confidence_level": rag_result.get("confidence_level", "unknown"),
                "total_sources": rag_result.get("total_sources", 0),
                "processing_time": rag_result.get("processing_time", 0.0),
                "model": rag_result.get("model"),
                "usage": rag_result.get("usage", {}),
                "is_legal_document": rag_result.get("is_legal_document", False)
            }
            
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            raise
    
    # ==================== File Management ====================
    
    async def attach_file_to_conversation(
        self,
        conversation_id: str,
        file_data: Dict[str, Any]
    ) -> bool:
        """Attach file to conversation"""
        try:
            logger.info(f"Attaching file to conversation {conversation_id}")
            db = await self._get_db()
            
            logger.info(f"Database obtained, updating conversation with file: {file_data.get('filename')}")
            
            result = await db[self.conversations_collection].update_one(
                {"_id": ObjectId(conversation_id)},
                {"$push": {"attached_files": file_data}}
            )
            
            logger.info(f"Update result: matched={result.matched_count}, modified={result.modified_count}")
            
            if result.matched_count == 0:
                logger.error(f"Conversation {conversation_id} not found in database!")
                return False
            
            if result.modified_count == 0:
                logger.warning(f"Conversation {conversation_id} was found but not modified!")
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error attaching file: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return False
    
    async def remove_file_from_conversation(
        self,
        conversation_id: str,
        file_id: str
    ) -> bool:
        """Remove file from conversation and delete from disk"""
        try:
            db = await self._get_db()
            
            # Get conversation to find file path
            conversation = await db[self.conversations_collection].find_one(
                {"_id": ObjectId(conversation_id)}
            )
            
            if not conversation:
                return False
            
            # Find file in attached_files
            file_to_remove = None
            for file in conversation.get("attached_files", []):
                if file.get("file_id") == file_id:
                    file_to_remove = file
                    break
            
            if not file_to_remove:
                return False
            
            # Delete file from disk
            file_path = file_to_remove.get("file_path")
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted file from disk: {file_path}")
            
            # Remove from conversation
            result = await db[self.conversations_collection].update_one(
                {"_id": ObjectId(conversation_id)},
                {"$pull": {"attached_files": {"file_id": file_id}}}
            )
            
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error removing file: {e}")
            return False


# Global instance
chat_service = ChatService()
