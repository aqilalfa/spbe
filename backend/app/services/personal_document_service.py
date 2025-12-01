"""
Personal Document Service
Handles user-specific private documents that are only visible to the owner
"""
import os
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from bson import ObjectId
from fastapi import UploadFile

from app.database import Database, get_vector_db
from app.services.vector_service import VectorStorageService
from app.utils.document_processor import extract_text_from_file, chunk_text
from app.utils.logger import setup_logger

logger = setup_logger()


class PersonalDocumentService:
    """Service for managing user's personal/private documents"""
    
    def __init__(self):
        pass
    
    def _get_vector_service(self) -> VectorStorageService:
        """Get vector service instance"""
        vector_client = get_vector_db()
        return VectorStorageService(vector_client)
    
    async def upload_personal_document(
        self,
        user_id: str,
        file: UploadFile,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload a personal document (only visible to the owner user)
        
        Args:
            user_id: Owner user ID
            file: Uploaded file
            description: Optional description
            
        Returns:
            Dict with success status and document info
        """
        try:
            db = Database.get_db()
            
            # Validate file
            if not file.filename:
                return {
                    "success": False,
                    "message": "No filename provided"
                }
            
            # Generate unique filename
            file_ext = os.path.splitext(file.filename)[1].lower()
            unique_filename = f"{uuid.uuid4()}{file_ext}"
            
            # Create personal uploads directory
            personal_dir = os.path.join("uploads", "personal", user_id)
            os.makedirs(personal_dir, exist_ok=True)
            
            file_path = os.path.join(personal_dir, unique_filename)
            
            # Save file
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)
            
            # Extract text
            extracted_text = extract_text_from_file(file_path)
            
            if not extracted_text or not extracted_text.strip():
                os.remove(file_path)
                return {
                    "success": False,
                    "message": "Could not extract text from file"
                }
            
            # Process and chunk text
            chunks = chunk_text(
                text=extracted_text,
                chunk_size=500,
                chunk_overlap=50
            )
            
            # Create embeddings and store in personal ChromaDB collection
            collection_name = f"personal_user_{user_id}"
            
            document_id = str(uuid.uuid4())
            
            # Prepare metadata for each chunk
            metadatas = []
            for i, chunk in enumerate(chunks):
                metadatas.append({
                    "document_id": document_id,
                    "user_id": user_id,
                    "filename": file.filename,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "file_type": file_ext,
                    "source": "personal",
                    "uploaded_at": datetime.utcnow().isoformat()
                })
            
            # Store in ChromaDB
            chunk_ids = [f"{document_id}_chunk_{i}" for i in range(len(chunks))]
            
            vector_service = self._get_vector_service()
            vector_service.add_documents(
                collection_name=collection_name,
                texts=chunks,
                metadatas=metadatas,
                ids=chunk_ids
            )
            
            # Save metadata to MongoDB
            doc_metadata = {
                "document_id": document_id,
                "user_id": user_id,
                "filename": file.filename,
                "original_filename": file.filename,
                "file_path": file_path,
                "file_size": len(content),
                "file_type": file_ext,
                "description": description,
                "chunks_count": len(chunks),
                "collection_name": collection_name,
                "source": "personal",
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_active": True
            }
            
            await db.personal_documents.insert_one(doc_metadata)
            
            logger.info(f"Personal document uploaded: {file.filename} for user {user_id}")
            
            return {
                "success": True,
                "message": "Personal document uploaded successfully",
                "data": {
                    "document_id": document_id,
                    "filename": file.filename,
                    "chunks_count": len(chunks),
                    "file_size": len(content),
                    "collection_name": collection_name
                }
            }
            
        except Exception as e:
            logger.error(f"Error uploading personal document: {str(e)}")
            return {
                "success": False,
                "message": f"Error uploading document: {str(e)}"
            }
    
    async def list_personal_documents(self, user_id: str) -> Dict[str, Any]:
        """List all personal documents for a user"""
        try:
            db = Database.get_db()
            
            documents = await db.personal_documents.find(
                {
                    "user_id": user_id,
                    "is_active": True
                }
            ).sort("created_at", -1).to_list(100)
            
            # Format response
            docs_list = []
            for doc in documents:
                docs_list.append({
                    "document_id": doc["document_id"],
                    "filename": doc["filename"],
                    "file_type": doc["file_type"],
                    "file_size": doc["file_size"],
                    "chunks_count": doc["chunks_count"],
                    "description": doc.get("description"),
                    "created_at": doc["created_at"].isoformat(),
                    "updated_at": doc["updated_at"].isoformat()
                })
            
            return {
                "success": True,
                "data": docs_list,
                "total": len(docs_list)
            }
            
        except Exception as e:
            logger.error(f"Error listing personal documents: {str(e)}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def delete_personal_document(
        self,
        user_id: str,
        document_id: str
    ) -> Dict[str, Any]:
        """Delete a personal document"""
        try:
            db = Database.get_db()
            
            # Find document
            doc = await db.personal_documents.find_one({
                "document_id": document_id,
                "user_id": user_id
            })
            
            if not doc:
                return {
                    "success": False,
                    "message": "Document not found or access denied"
                }
            
            # Delete from ChromaDB
            collection_name = doc["collection_name"]
            
            # Find all chunk IDs
            chunk_ids = [
                f"{document_id}_chunk_{i}" 
                for i in range(doc["chunks_count"])
            ]
            
            vector_service = self._get_vector_service()
            vector_service.delete_documents(
                collection_name=collection_name,
                ids=chunk_ids
            )
            
            # Delete file from disk
            if os.path.exists(doc["file_path"]):
                os.remove(doc["file_path"])
            
            # Mark as deleted in MongoDB
            await db.personal_documents.update_one(
                {"document_id": document_id},
                {
                    "$set": {
                        "is_active": False,
                        "deleted_at": datetime.utcnow()
                    }
                }
            )
            
            logger.info(f"Personal document deleted: {document_id}")
            
            return {
                "success": True,
                "message": "Document deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting personal document: {str(e)}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def query_personal_documents(
        self,
        user_id: str,
        query: str,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Query user's personal documents"""
        try:
            collection_name = f"personal_user_{user_id}"
            
            vector_service = self._get_vector_service()
            search_result = vector_service.search_documents(
                collection_name=collection_name,
                query_text=query,
                n_results=top_k
            )
            
            # Parse results to match expected format
            results = []
            if search_result and "documents" in search_result:
                documents = search_result["documents"][0] if search_result["documents"] else []
                metadatas = search_result["metadatas"][0] if search_result["metadatas"] else []
                distances = search_result["distances"][0] if search_result["distances"] else []
                
                for i, (doc, metadata, distance) in enumerate(zip(documents, metadatas, distances)):
                    # Convert distance to similarity score (1 - distance)
                    similarity = 1.0 - distance
                    results.append({
                        "text": doc,
                        "metadata": metadata,
                        "score": similarity,
                        "similarity": similarity
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Error querying personal documents: {str(e)}")
            return []
