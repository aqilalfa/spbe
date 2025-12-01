"""
Retriever Agent
Mengambil dokumen relevan dari basis data internal yang telah di-embedding menggunakan vector database
"""

import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class RetrieverAgent:
    """
    Agent untuk menelusuri dokumen hukum dan kebijakan yang relevan 
    dari basis data internal yang telah di-embedding menggunakan vector database
    """
    
    def __init__(self):
        self.name = "Retriever Agent"
        self.description = "Menelusuri dokumen hukum dan kebijakan yang relevan dari basis data internal"
    
    async def retrieve(
        self, 
        query: str, 
        document_service, 
        collection_name: str, 
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents dari vector database
        
        Args:
            query: User query untuk dicari
            document_service: Document service instance untuk akses vector database
            collection_name: Nama collection di vector database
            top_k: Jumlah dokumen yang diambil
            
        Returns:
            List of relevant chunks dengan metadata lengkap
        """
        try:
            logger.info(f"[Retriever Agent] Mencari dokumen untuk query: {query[:50]}...")
            
            # Search documents menggunakan vector database
            search_result = await document_service.search_documents(
                query=query,
                collection_name=collection_name,
                top_k=top_k,
                similarity_threshold=0.25,
                enable_hybrid_search=True  # Menggunakan hybrid search (vector + keyword)
            )
            
            chunks = search_result.get("results", [])
            logger.info(f"[Retriever Agent] Ditemukan {len(chunks)} dokumen relevan")
            
            # Log informasi dokumen yang ditemukan
            for i, chunk in enumerate(chunks[:5], 1):  # Log top 5
                metadata = chunk.get('metadata', {})
                doc_type = metadata.get('document_type', 'Unknown')
                doc_num = metadata.get('document_number', '')
                logger.debug(f"[Retriever Agent] [{i}] {doc_type} {doc_num}")
            
            return chunks
            
        except Exception as e:
            logger.error(f"[Retriever Agent] Error saat mencari dokumen: {e}")
            return []

