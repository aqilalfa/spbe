"""
Chat API Endpoints
"""
import logging
import os
import shutil
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from pydantic import BaseModel, Field

from app.api.dependencies import get_current_user
from app.models.user import User
from app.services.chat_service import chat_service
from app.core.response import success_response, error_response
from app.utils.document_processor import extract_text_from_file, chunk_text
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


# ==================== Request/Response Models ====================

class CreateConversationRequest(BaseModel):
    """Request to create new conversation"""
    title: Optional[str] = Field("New Conversation", description="Conversation title")
    collection_name: Optional[str] = Field(None, description="Vector collection to search")
    rag_config: Optional[dict] = Field(None, description="RAG configuration")


class ChatRequest(BaseModel):
    """Request to send chat message"""
    message: str = Field(..., description="User message", min_length=1)


class UpdateConversationRequest(BaseModel):
    """Request to update conversation"""
    title: Optional[str] = None
    tags: Optional[List[str]] = None
    is_archived: Optional[bool] = None
    rag_config: Optional[dict] = None


# ==================== Conversation Endpoints ====================

@router.post("/conversations")
async def create_conversation(
    request: CreateConversationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Create a new conversation
    
    - **title**: Conversation title (optional)
    - **collection_name**: Vector collection to search (optional)
    - **rag_config**: RAG configuration (optional)
    """
    try:
        conversation = await chat_service.create_conversation(
            user_id=str(current_user.id),
            title=request.title,
            collection_name=request.collection_name,
            rag_config=request.rag_config
        )
        
        return success_response(
            data=conversation,
            message="Conversation created successfully"
        )
        
    except Exception as e:
        logger.error(f"Error creating conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create conversation: {str(e)}"
        )


@router.get("/conversations")
async def list_conversations(
    skip: int = Query(0, ge=0, description="Number of conversations to skip"),
    limit: int = Query(50, ge=1, le=100, description="Maximum conversations to return"),
    include_archived: bool = Query(False, description="Include archived conversations"),
    current_user: User = Depends(get_current_user)
):
    """
    List user's conversations
    
    - **skip**: Pagination offset
    - **limit**: Maximum results (1-100)
    - **include_archived**: Include archived conversations
    """
    try:
        conversations = await chat_service.list_conversations(
            user_id=str(current_user.id),
            skip=skip,
            limit=limit,
            include_archived=include_archived
        )
        
        return success_response(
            data={
                "conversations": conversations,
                "total": len(conversations),
                "skip": skip,
                "limit": limit
            }
        )
        
    except Exception as e:
        logger.error(f"Error listing conversations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list conversations: {str(e)}"
        )


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get conversation details
    
    - **conversation_id**: Conversation ID
    """
    try:
        conversation = await chat_service.get_conversation(
            conversation_id=conversation_id,
            user_id=str(current_user.id)
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return success_response(data=conversation)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get conversation: {str(e)}"
        )


@router.patch("/conversations/{conversation_id}")
async def update_conversation(
    conversation_id: str,
    request: UpdateConversationRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Update conversation
    
    - **conversation_id**: Conversation ID
    - **title**: New title (optional)
    - **tags**: Tags (optional)
    - **is_archived**: Archive status (optional)
    - **rag_config**: RAG configuration (optional)
    """
    try:
        # Build updates dict
        updates = {}
        if request.title is not None:
            updates["title"] = request.title
        if request.tags is not None:
            updates["tags"] = request.tags
        if request.is_archived is not None:
            updates["is_archived"] = request.is_archived
        if request.rag_config is not None:
            updates["rag_config"] = request.rag_config
        
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No fields to update"
            )
        
        updated = await chat_service.update_conversation(
            conversation_id=conversation_id,
            user_id=str(current_user.id),
            **updates
        )
        
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or not modified"
            )
        
        return success_response(message="Conversation updated successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update conversation: {str(e)}"
        )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Delete conversation and all its messages
    
    - **conversation_id**: Conversation ID
    """
    try:
        deleted = await chat_service.delete_conversation(
            conversation_id=conversation_id,
            user_id=str(current_user.id)
        )
        
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        return success_response(message="Conversation deleted successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete conversation: {str(e)}"
        )


# ==================== Message Endpoints ====================

@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: str,
    skip: int = Query(0, ge=0, description="Number of messages to skip"),
    limit: int = Query(100, ge=1, le=200, description="Maximum messages to return"),
    current_user: User = Depends(get_current_user)
):
    """
    Get messages from conversation
    
    - **conversation_id**: Conversation ID
    - **skip**: Pagination offset
    - **limit**: Maximum results (1-200)
    """
    try:
        # Verify conversation belongs to user
        conversation = await chat_service.get_conversation(
            conversation_id=conversation_id,
            user_id=str(current_user.id)
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        messages = await chat_service.get_messages(
            conversation_id=conversation_id,
            skip=skip,
            limit=limit
        )
        
        return success_response(
            data={
                "messages": messages,
                "total": len(messages),
                "skip": skip,
                "limit": limit
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting messages: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get messages: {str(e)}"
        )


@router.post("/conversations/{conversation_id}/messages")
async def send_message(
    conversation_id: str,
    request: ChatRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Send message and get RAG response
    
    - **conversation_id**: Conversation ID
    - **message**: User message
    
    Returns answer with sources and metadata
    """
    try:
        logger.info(f"Sending message to conversation {conversation_id}: {request.message[:50]}...")
        
        result = await chat_service.chat(
            conversation_id=conversation_id,
            user_id=str(current_user.id),
            query=request.message
        )
        
        logger.info(f"Chat result received, answer length: {len(result.get('answer', ''))}, sources: {len(result.get('sources', []))}")
        
        response = success_response(
            data=result,
            message="Message sent successfully"
        )
        
        logger.info(f"Sending response back to client")
        
        return response
        
    except RuntimeError as e:
        error_msg = str(e)
        # Check if this is a detailed LLM provider error
        if "provider tidak dapat digunakan" in error_msg or "provider not available" in error_msg.lower():
            logger.error(f"LLM Provider Error:\n{error_msg}")
            # Return detailed error to frontend
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=error_msg  # Preserve detailed error message
            )
        else:
            logger.error(f"RuntimeError in send_message: {error_msg}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to send message: {error_msg}"
            )
    except ValueError as e:
        logger.error(f"ValueError in send_message: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send message: {str(e)}"
        )


# ==================== Quick Chat (No Conversation) ====================

@router.post("/ask")
async def quick_ask(
    request: ChatRequest,
    collection_name: Optional[str] = Query(None, description="Vector collection"),
    top_k: int = Query(5, ge=1, le=10, description="Number of sources"),
    current_user: User = Depends(get_current_user)
):
    """
    Quick question without creating conversation
    
    - **message**: Question to ask
    - **collection_name**: Vector collection to search (optional)
    - **top_k**: Number of source documents (1-10)
    
    Returns answer with sources but doesn't save to conversation history
    """
    try:
        from app.services.rag_service import rag_service
        
        result = await rag_service.answer_question(
            query=request.message,
            collection_name=collection_name,
            top_k=top_k,
            similarity_threshold=0.0
        )
        
        return success_response(data=result)
        
    except Exception as e:
        logger.error(f"Error in quick ask: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to answer question: {str(e)}"
        )


# ==================== File Upload Endpoint (ChatGPT-style) ====================

@router.post("/conversations/{conversation_id}/upload-file")
async def upload_file_to_conversation(
    conversation_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """
    Upload file to conversation (temporary, like ChatGPT)
    
    - **File types**: PDF, DOCX, DOC, TXT, MD
    - **Max size**: 10MB
    - **Scope**: File only available in this conversation
    - **Lifecycle**: Deleted when conversation is deleted
    """
    try:
        logger.info(f"Upload file request: conversation_id={conversation_id}, filename={file.filename}")
        
        # 1. Verify conversation belongs to user
        conversation = await chat_service.get_conversation(conversation_id, str(current_user.id))
        if not conversation:
            logger.warning(f"Conversation {conversation_id} not found for user {current_user.id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        logger.info(f"Conversation verified, user_id={current_user.id}")
        
        # 2. Validate file type
        allowed_extensions = {'.pdf', '.docx', '.doc', '.txt', '.md'}
        file_ext = os.path.splitext(file.filename)[1].lower()
        logger.info(f"File extension: {file_ext}")
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type {file_ext} not allowed. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # 3. Read and validate file size (max 10MB)
        content = await file.read()
        file_size = len(content)
        max_size = 10 * 1024 * 1024  # 10MB
        
        if file_size > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size ({file_size} bytes) exceeds maximum ({max_size} bytes)"
            )
        
        # 4. Save file to temp folder
        temp_dir = f"uploads/temp/{conversation_id}"
        os.makedirs(temp_dir, exist_ok=True)
        
        file_id = str(uuid.uuid4())
        safe_filename = f"{file_id}_{file.filename}"
        file_path = os.path.join(temp_dir, safe_filename)
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        logger.info(f"File saved to: {file_path}")
        
        # 5. Extract text from file
        try:
            extracted_text = extract_text_from_file(file_path)
            logger.info(f"Extracted text length: {len(extracted_text)} characters")
        except Exception as e:
            logger.error(f"Error extracting text: {e}")
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to extract text from file: {str(e)}"
            )
        
        if not extracted_text or len(extracted_text.strip()) < 10:
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File appears to be empty or unreadable"
            )
        
        # 6. Chunk text
        chunks = chunk_text(
            text=extracted_text,
            chunk_size=500,
            chunk_overlap=50
        )
        
        logger.info(f"Created {len(chunks)} chunks from file")
        
        # 7. Generate embeddings for all chunks
        chunk_data = []
        for i, text_chunk in enumerate(chunks):
            try:
                embedding = embedding_service.embed_text(text_chunk)  # Already returns list
                chunk_data.append({
                    "text": text_chunk,
                    "embedding": embedding,  # Already a list, no need for .tolist()
                    "index": i
                })
            except Exception as e:
                logger.error(f"Error generating embedding for chunk {i}: {e}")
                # Continue with other chunks
        
        if not chunk_data:
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to generate embeddings for file"
            )
        
        logger.info(f"Generated embeddings for {len(chunk_data)} chunks")
        
        # 8. Store file data in conversation
        from datetime import datetime
        
        file_data = {
            "file_id": file_id,
            "filename": file.filename,
            "file_path": file_path,
            "file_size": file_size,
            "chunks": chunk_data,
            "chunks_count": len(chunk_data),
            "uploaded_at": datetime.utcnow().isoformat()
        }
        
        # Update conversation with attached file
        result = await chat_service.attach_file_to_conversation(
            conversation_id=conversation_id,
            file_data=file_data
        )
        
        logger.info(f"File attached to conversation {conversation_id}: {file.filename}")
        
        return success_response(
            data={
                "file_id": file_id,
                "filename": file.filename,
                "file_size": file_size,
                "chunks_count": len(chunk_data),
                "message": "File uploaded successfully"
            },
            message="File uploaded and processed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file: {str(e)}"
        )


@router.delete("/conversations/{conversation_id}/files/{file_id}")
async def remove_file_from_conversation(
    conversation_id: str,
    file_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Remove attached file from conversation
    """
    try:
        # Verify conversation belongs to user
        conversation = await chat_service.get_conversation(conversation_id, str(current_user.id))
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Remove file
        result = await chat_service.remove_file_from_conversation(
            conversation_id=conversation_id,
            file_id=file_id
        )
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found in conversation"
            )
        
        return success_response(
            message="File removed successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error removing file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove file: {str(e)}"
        )
