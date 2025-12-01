"""
Document Management API
Endpoints for uploading, searching, and managing documents
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from app.services.document_service import document_service
from app.api.dependencies import get_current_user
from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger()

router = APIRouter(prefix="/documents", tags=["documents"])


# ========== Document Upload Schemas ==========

class DocumentUploadResponse(BaseModel):
    """Response after uploading a document"""
    document_id: str
    filename: str
    file_type: str
    file_size: int
    chunks_created: int
    collection_name: str
    processing_time: float
    message: str = "Document uploaded successfully"


# ========== Document Search Schemas ==========

class DocumentSearchRequest(BaseModel):
    """Request to search documents"""
    query: str = Field(..., min_length=1, description="Search query")
    collection_name: Optional[str] = Field(None, description="Collection to search in")
    top_k: int = Field(5, ge=1, le=50, description="Number of results")
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Minimum similarity score")
    filters: Optional[dict] = Field(None, description="Metadata filters")


class DocumentSearchResult(BaseModel):
    """Single search result"""
    document_id: str
    chunk_id: str
    text: str
    score: float
    metadata: dict


class DocumentSearchResponse(BaseModel):
    """Response from document search"""
    query: str
    results: List[DocumentSearchResult]
    total_results: int
    search_time: float


# ========== Document List Schemas ==========

class DocumentListItem(BaseModel):
    """Single document in list"""
    document_id: str
    filename: str
    file_type: str
    file_size: int
    chunks_count: int
    collection_name: str
    uploaded_at: str


class DocumentListResponse(BaseModel):
    """Response with list of documents"""
    documents: List[DocumentListItem]
    total: int
    page: int
    page_size: int


# ========== Document Details Schema ==========

class DocumentDetailResponse(BaseModel):
    """Detailed document information"""
    document_id: str
    filename: str
    file_type: str
    file_size: int
    chunks_count: int
    collection_name: str
    uploaded_at: str
    chunks: List[dict]
    metadata: dict


# ========== Document Delete Schema ==========

class DocumentDeleteResponse(BaseModel):
    """Response after deleting document"""
    document_id: str
    chunks_deleted: int
    message: str


# ========== Collection Schemas ==========

class CollectionInfo(BaseModel):
    """Collection information"""
    name: str
    count: int
    metadata: Optional[dict] = None


class CollectionListResponse(BaseModel):
    """Response with list of collections"""
    collections: List[CollectionInfo]
    total: int


class CollectionCreateRequest(BaseModel):
    """Request to create a collection"""
    name: str = Field(..., min_length=1, description="Collection name")
    metadata: Optional[dict] = Field(None, description="Collection metadata")


class CollectionCreateResponse(BaseModel):
    """Response after creating collection"""
    name: str
    message: str = "Collection created successfully"


# ========== Chunk Preview & Edit Schemas ==========

class ChunkItem(BaseModel):
    """Single chunk item"""
    index: int
    text: str
    char_count: int
    metadata: Optional[dict] = None


class DocumentPreviewResponse(BaseModel):
    """Response after uploading for preview"""
    temp_id: str
    filename: str
    file_type: str
    file_size: int
    total_chunks: int
    chunks: List[ChunkItem]
    message: str = "Document chunked successfully. Review and edit before saving."


class EditedChunk(BaseModel):
    """Edited chunk from frontend"""
    index: int
    text: str = Field(..., min_length=1, description="Chunk text (cannot be empty)")


class SaveChunksRequest(BaseModel):
    """Request to save edited chunks"""
    temp_id: str = Field(..., description="Temporary document ID from preview")
    filename: str = Field(..., min_length=1, description="Document filename")
    title: Optional[str] = Field(None, description="Document title")
    collection_name: Optional[str] = Field(None, description="Collection name")
    chunks: List[EditedChunk] = Field(..., min_items=1, description="Edited chunks")


class SaveChunksResponse(BaseModel):
    """Response after saving chunks to knowledge base"""
    document_id: str
    filename: str
    chunks_saved: int
    collection_name: str
    processing_time: float
    message: str = "Document saved to knowledge base successfully"


# ========== API Endpoints ==========

@router.post("/upload", response_model=DocumentPreviewResponse)
async def upload_document_for_preview(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload document and preview chunks for editing
    
    This is the ONLY upload endpoint. It allows admin to review and edit
    chunks before saving to the knowledge base.
    
    Flow:
    1. Upload file → Preview chunks
    2. Edit chunks (frontend)
    3. Save to knowledge base (via /save-chunks endpoint)
    
    - **file**: Document file (PDF, DOCX, TXT, MD)
    
    Returns temporary ID and chunks for editing
    """
    try:
        # Validate file extension
        file_ext = file.filename.split(".")[-1].lower()
        if file_ext not in settings.allowed_extensions_list:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}"
            )
        
        # Check file size
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes"
            )
        
        logger.info(f"User {current_user.username} uploading document for preview: {file.filename}")
        
        # Preview chunks (does NOT save to DB/Vector yet)
        result = document_service.preview_document_chunks(
            file=file.file,
            filename=file.filename
        )
        
        return DocumentPreviewResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/save-chunks", response_model=SaveChunksResponse)
async def save_edited_chunks(
    request: SaveChunksRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Save edited chunks to knowledge base (MongoDB + Vector DB)
    
    After admin reviews and edits chunks in the preview UI, this endpoint
    commits the final chunks to the database.
    
    - **temp_id**: Temporary document ID from preview
    - **filename**: Document filename
    - **title**: Optional document title
    - **collection_name**: Optional collection name
    - **chunks**: List of edited chunks
    """
    try:
        logger.info(f"User {current_user.username} saving {len(request.chunks)} edited chunks for: {request.filename}")
        
        # Save edited chunks to knowledge base
        result = document_service.save_edited_chunks(
            temp_id=request.temp_id,
            filename=request.filename,
            title=request.title,
            collection_name=request.collection_name,
            edited_chunks=request.chunks,
            user_id=current_user.id
        )
        
        return SaveChunksResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Save chunks error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search", response_model=DocumentSearchResponse)
async def search_documents(
    request: DocumentSearchRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Search for documents using semantic search
    
    - **query**: Search text
    - **collection_name**: Optional collection to search
    - **top_k**: Number of results (default: 5)
    - **similarity_threshold**: Minimum score (default: 0.7)
    - **filters**: Optional metadata filters
    """
    try:
        logger.info(f"User {current_user.username} searching: {request.query}")
        
        result = await document_service.search_documents(
            query=request.query,
            collection_name=request.collection_name,
            top_k=request.top_k,
            similarity_threshold=request.similarity_threshold,
            filters=request.filters
        )
        
        # Return direct - validated by response_model
        return DocumentSearchResponse(**result)
        
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=DocumentListResponse)
async def list_documents(
    collection_name: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """
    List all documents
    
    - **collection_name**: Optional collection filter
    - **page**: Page number (default: 1)
    - **page_size**: Items per page (default: 20)
    """
    try:
        result = document_service.list_documents(
            collection_name=collection_name,
            page=page,
            page_size=page_size
        )
        
        # Return direct - validated by response_model
        return DocumentListResponse(**result)
        
    except Exception as e:
        logger.error(f"List error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document_details(
    document_id: str,
    collection_name: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Get detailed information about a document
    
    - **document_id**: Document ID
    - **collection_name**: Optional collection name
    """
    try:
        result = document_service.get_document_details(
            document_id=document_id,
            collection_name=collection_name
        )
        
        if not result:
            raise HTTPException(status_code=404, detail="Document not found")
        
        # Return direct - validated by response_model
        return DocumentDetailResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get details error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}", response_model=DocumentDeleteResponse)
async def delete_document(
    document_id: str,
    collection_name: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a document and all its chunks
    
    - **document_id**: Document ID
    - **collection_name**: Optional collection name
    """
    try:
        logger.info(f"User {current_user.username} deleting: {document_id}")
        
        result = document_service.delete_document(
            document_id=document_id,
            collection_name=collection_name
        )
        
        # Return direct - validated by response_model
        return DocumentDeleteResponse(**result)
        
    except Exception as e:
        logger.error(f"Delete error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/collections/", response_model=CollectionListResponse)
async def list_collections(
    current_user: dict = Depends(get_current_user)
):
    """
    List all collections
    """
    try:
        collections = document_service.list_collections()
        
        # Return direct - validated by response_model
        return CollectionListResponse(
            collections=collections,
            total=len(collections)
        )
        
    except Exception as e:
        logger.error(f"List collections error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
