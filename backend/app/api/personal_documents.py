"""
Personal Documents API
Endpoints for managing user's private documents
"""
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from typing import Optional

from app.api.dependencies import get_current_user
from app.models.user import User
from app.services.personal_document_service import PersonalDocumentService
from app.core.response import success_response, error_response

router = APIRouter(prefix="/personal-docs", tags=["Personal Documents"])

personal_doc_service = PersonalDocumentService()


@router.post("/upload")
async def upload_personal_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a personal document (private, only visible to you)
    
    - **file**: PDF, DOCX, TXT, MD, or image file
    - **description**: Optional description
    
    Personal documents are stored separately and only accessible by you.
    """
    # Validate file size (max 10MB)
    content = await file.read()
    await file.seek(0)
    
    if len(content) > 10 * 1024 * 1024:  # 10MB
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 10MB limit"
        )
    
    # Validate file type
    allowed_extensions = ['.pdf', '.docx', '.doc', '.txt', '.md', '.jpg', '.jpeg', '.png']
    file_ext = file.filename.split('.')[-1].lower()
    
    if f'.{file_ext}' not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type not supported. Allowed: {', '.join(allowed_extensions)}"
        )
    
    result = await personal_doc_service.upload_personal_document(
        user_id=str(current_user.id),
        file=file,
        description=description
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return success_response(
        data=result["data"],
        message="Personal document uploaded successfully"
    )


@router.get("/list")
async def list_personal_documents(
    current_user: User = Depends(get_current_user)
):
    """
    List all your personal documents
    
    Returns only documents uploaded by you.
    """
    result = await personal_doc_service.list_personal_documents(
        user_id=str(current_user.id)
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return success_response(
        data=result["data"],
        message=f"Found {result['total']} personal documents"
    )


@router.delete("/{document_id}")
async def delete_personal_document(
    document_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Delete a personal document
    
    You can only delete your own documents.
    """
    result = await personal_doc_service.delete_personal_document(
        user_id=str(current_user.id),
        document_id=document_id
    )
    
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["message"])
    
    return success_response(
        message="Personal document deleted successfully"
    )
