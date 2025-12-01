"""
Vector Storage Service
ChromaDB operations for document storage and retrieval
"""

import chromadb
from typing import List, Dict, Optional, Any
import logging
import uuid
from datetime import datetime
import numpy as np

from app.config import settings
from app.services.embedding_service import get_embedding_service

logger = logging.getLogger(__name__)


class VectorStorageService:
    """Service for vector database operations"""
    
    def __init__(self, chroma_client: chromadb.Client):
        self.client = chroma_client
        self.embedding_service = get_embedding_service()
        self.default_collection_name = settings.CHROMA_COLLECTION_NAME
    
    def create_collection(
        self,
        name: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> chromadb.Collection:
        """
        Create a new collection
        
        Args:
            name: Collection name
            metadata: Optional collection metadata
            
        Returns:
            ChromaDB Collection object
        """
        try:
            # ChromaDB 0.5+ requires non-empty metadata
            collection_metadata = metadata or {"created_at": datetime.now().isoformat()}
            collection = self.client.create_collection(
                name=name,
                metadata=collection_metadata
            )
            logger.info(f"Collection created: {name}")
            return collection
        except Exception as e:
            logger.error(f"Failed to create collection {name}: {e}")
            raise RuntimeError(f"Failed to create collection: {e}")
    
    def get_collection(self, name: str) -> chromadb.Collection:
        """Get existing collection"""
        try:
            return self.client.get_collection(name=name)
        except Exception as e:
            logger.error(f"Failed to get collection {name}: {e}")
            raise RuntimeError(f"Collection not found: {name}")
    
    def get_or_create_collection(
        self,
        name: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> chromadb.Collection:
        """Get collection or create if doesn't exist"""
        try:
            # ChromaDB 0.5+ requires non-empty metadata
            collection_metadata = metadata or {"created_at": datetime.now().isoformat()}
            return self.client.get_or_create_collection(
                name=name,
                metadata=collection_metadata
            )
        except Exception as e:
            logger.error(f"Failed to get/create collection {name}: {e}")
            raise RuntimeError(f"Failed to get/create collection: {e}")
    
    def delete_collection(self, name: str) -> bool:
        """Delete a collection"""
        try:
            self.client.delete_collection(name=name)
            logger.info(f"Collection deleted: {name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection {name}: {e}")
            return False
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """List all collections"""
        try:
            collections = self.client.list_collections()
            return [
                {
                    "name": col.name,
                    "metadata": col.metadata,
                    "count": col.count()
                }
                for col in collections
            ]
        except Exception as e:
            logger.error(f"Failed to list collections: {e}")
            return []
    
    def add_documents(
        self,
        collection_name: str,
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """
        Add documents to collection
        
        Args:
            collection_name: Target collection name
            texts: List of document texts
            metadatas: Optional metadata for each document
            ids: Optional custom IDs (will generate UUID if not provided)
            
        Returns:
            List of document IDs
        """
        try:
            collection = self.get_or_create_collection(collection_name)
            
            # Generate IDs if not provided
            if ids is None:
                ids = [str(uuid.uuid4()) for _ in texts]
            
            # Add timestamp to metadata
            if metadatas is None:
                metadatas = [{} for _ in texts]
            
            # Clean metadata - remove None values and ensure proper types
            cleaned_metadatas = []
            for metadata in metadatas:
                if "created_at" not in metadata:
                    metadata["created_at"] = datetime.utcnow().isoformat()
                
                # Filter out None values and convert to proper types
                cleaned_metadata = {}
                for key, value in metadata.items():
                    if value is not None:
                        # Ensure value is str, int, float, or bool
                        if isinstance(value, (str, int, float, bool)):
                            cleaned_metadata[key] = value
                        else:
                            # Convert other types to string
                            cleaned_metadata[key] = str(value)
                
                cleaned_metadatas.append(cleaned_metadata)
            
            # Generate embeddings
            embeddings = self.embedding_service.embed_texts(texts)
            
            # Add to collection
            collection.add(
                documents=texts,
                embeddings=embeddings,
                metadatas=cleaned_metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(texts)} documents to collection {collection_name}")
            return ids
            
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise RuntimeError(f"Failed to add documents: {e}")
    
    def search_documents(
        self,
        collection_name: str,
        query_text: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Search for similar documents
        
        Args:
            collection_name: Collection to search
            query_text: Search query text
            n_results: Number of results to return
            where: Metadata filters
            where_document: Document content filters
            
        Returns:
            Search results with documents, distances, and metadata
        """
        try:
            collection = self.get_or_create_collection(collection_name)
            
            # Generate query embedding
            query_embedding = self.embedding_service.embed_text(query_text)
            
            # Search
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                where_document=where_document
            )
            
            # Format results
            formatted_results = {
                "ids": results["ids"][0] if results["ids"] else [],
                "documents": results["documents"][0] if results["documents"] else [],
                "distances": results["distances"][0] if results["distances"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else []
            }
            
            logger.info(f"Search completed: {len(formatted_results['ids'])} results")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Failed to search documents: {e}")
            raise RuntimeError(f"Failed to search documents: {e}")
    
    async def query_with_filters(
        self,
        collection_name: str,
        query_text: str,
        filters: Dict[str, Any],
        n_results: int = 5
    ) -> Dict[str, Any]:
        """
        Query with metadata filters (for reference resolution)
        
        Args:
            collection_name: Collection name
            query_text: Query text (can be empty for metadata-only search)
            filters: Metadata filters
            n_results: Number of results
            
        Returns:
            Query results
        """
        try:
            collection = self.get_or_create_collection(collection_name)
            
            # Build where clause - CRITICAL FIX: ChromaDB requires $and operator for multiple filters
            valid_filters = []
            for key, value in filters.items():
                if value is not None:
                    # CRITICAL: Convert arrays/lists to scalar values for ChromaDB
                    # ChromaDB where clause requires scalar values (str, int, float, bool)
                    if isinstance(value, (list, tuple, np.ndarray)):
                        # If it's an array/list, take first element if single element array
                        # Otherwise, skip this filter (can't use array in ChromaDB where)
                        if len(value) == 1:
                            value = value[0]
                        else:
                            logger.warning(f"Filter '{key}' has array value with {len(value)} elements, skipping")
                            continue
                    # Ensure value is a valid scalar type for ChromaDB
                    if isinstance(value, (str, int, float, bool)):
                        valid_filters.append({key: value})
                    else:
                        # Convert other types to string
                        valid_filters.append({key: str(value)})
            
            # CRITICAL: ChromaDB requires $and operator when multiple filters exist
            if len(valid_filters) == 0:
                where = {}
            elif len(valid_filters) == 1:
                where = valid_filters[0]
            else:
                where = {"$and": valid_filters}
            
            # If query_text is empty, use a dummy embedding (metadata-only search)
            if not query_text:
                # CRITICAL FIX: Skip sample embedding retrieval to avoid numpy array ambiguity
                # Use zero embedding as dummy - this is safe and works for metadata-only queries
                query_embedding = [0.0] * 384  # MiniLM dimension
            else:
                query_embedding = self.embedding_service.embed_text(query_text)
                # Ensure it's a list
                if isinstance(query_embedding, np.ndarray):
                    query_embedding = query_embedding.tolist()
            
            # Query
            # CRITICAL FIX: Use len() check instead of boolean evaluation to avoid numpy array ambiguity
            query_params = {
                "query_embeddings": [query_embedding],
                "n_results": n_results
            }
            # Only add where clause if dict is not empty (use len() to avoid ambiguous truth value)
            if isinstance(where, dict) and len(where) > 0:
                query_params["where"] = where
            
            results = collection.query(**query_params)
            
            # Format results
            formatted_results = {
                "ids": results["ids"][0] if results["ids"] else [],
                "documents": results["documents"][0] if results["documents"] else [],
                "distances": results["distances"][0] if results["distances"] else [],
                "metadatas": results["metadatas"][0] if results["metadatas"] else []
            }
            
            logger.info(f"Filtered query completed: {len(formatted_results['ids'])} results")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Failed to query with filters: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"ids": [], "documents": [], "distances": [], "metadatas": []}
    
    def delete_documents(
        self,
        collection_name: str,
        ids: List[str]
    ) -> bool:
        """Delete documents by IDs"""
        try:
            collection = self.get_or_create_collection(collection_name)
            collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents from {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            return False
    
    def update_documents(
        self,
        collection_name: str,
        ids: List[str],
        texts: Optional[List[str]] = None,
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Update existing documents"""
        try:
            collection = self.get_or_create_collection(collection_name)
            
            update_args = {"ids": ids}
            
            if texts:
                embeddings = self.embedding_service.embed_texts(texts)
                update_args["documents"] = texts
                update_args["embeddings"] = embeddings
            
            if metadatas:
                # Add updated_at timestamp
                for metadata in metadatas:
                    metadata["updated_at"] = datetime.utcnow().isoformat()
                update_args["metadatas"] = metadatas
            
            collection.update(**update_args)
            logger.info(f"Updated {len(ids)} documents in {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update documents: {e}")
            return False
    
    def get_collection_stats(self, collection_name: str) -> Dict[str, Any]:
        """Get collection statistics"""
        try:
            collection = self.get_or_create_collection(collection_name)
            return {
                "name": collection_name,
                "count": collection.count(),
                "metadata": collection.metadata
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            raise RuntimeError(f"Failed to get collection stats: {e}")
