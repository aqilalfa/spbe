"""
Document Service
Handles document processing, storage, and retrieval
"""

import os
import uuid
import time
from typing import List, Dict, Any, Optional, BinaryIO
from datetime import datetime
from pathlib import Path

from app.config import settings
from app.services.embedding_service import embedding_service
from app.services.vector_service import VectorStorageService
from app.services.hybrid_search import hybrid_search_service
from app.utils.document_processor import (
    extract_text_from_file,
    chunk_text,
    process_document
)
from app.utils.legal_document_processor import (
    process_document_intelligent,
    is_legal_document
)
from app.database import get_vector_db
from app.utils.logger import setup_logger
from app.utils.score_normalizer import validate_score

logger = setup_logger()


class DocumentService:
    """Service for document management operations"""
    
    def __init__(self):
        # Don't initialize vector client here - it's not ready yet at module load time
        # We'll get it lazily when needed
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def _get_vector_service(self) -> VectorStorageService:
        """Get vector service with current client (lazy initialization)"""
        vector_client = get_vector_db()
        if vector_client is None:
            raise RuntimeError("ChromaDB client not available. Ensure ChromaDB is running.")
        return VectorStorageService(vector_client)
    
    def upload_document(
        self,
        file: BinaryIO,
        filename: str,
        collection_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Upload and process a document
        
        Args:
            file: File object
            filename: Original filename
            collection_name: Collection to store in
            
        Returns:
            Dict with upload results
        """
        start_time = time.time()
        
        # Generate unique document ID
        document_id = str(uuid.uuid4())
        file_ext = Path(filename).suffix.lower()
        file_type = file_ext.lstrip('.')
        
        # Save file temporarily
        temp_path = self.upload_dir / f"{document_id}{file_ext}"
        
        try:
            # Save uploaded file (file.read() is synchronous for BinaryIO)
            content = file.read()
            file_size = len(content)
            
            with open(temp_path, 'wb') as f:
                f.write(content)
            
            logger.info(f"File saved: {filename} ({file_size} bytes)")
            
            # Extract text first (sudah include cleaning dan quality validation)
            text = extract_text_from_file(str(temp_path))
            
            # Validate extracted text quality
            from app.utils.text_cleaner import validate_text_quality
            text_quality = validate_text_quality(text)
            logger.info(f"Extracted text quality: {text_quality['quality_score']:.2f}")
            
            if not text_quality['is_valid']:
                logger.warning(f"Text quality rendah: {text_quality['issues']}")
            
            # Use intelligent document processing
            chunks = process_document_intelligent(
                text=text,
                filename=filename,
                file_type=file_type,
                use_legal_chunking=True  # Enable legal document detection
            )
            
            # Add base metadata to all chunks
            for chunk in chunks:
                chunk['metadata'].update({
                    "document_id": document_id,
                    "file_size": file_size,
                    "uploaded_at": datetime.now().isoformat()
                })
            
            logger.info(f"Document processed: {len(chunks)} chunks created")
            
            # Log quality metrics untuk monitoring
            if chunks:
                quality_scores = [c.get('metadata', {}).get('quality_score', 0) for c in chunks]
                if quality_scores:
                    avg_quality = sum(quality_scores) / len(quality_scores)
                    min_quality = min(quality_scores)
                    max_quality = max(quality_scores)
                    logger.info(
                        f"Chunk quality metrics - Avg: {avg_quality:.3f}, "
                        f"Min: {min_quality:.3f}, Max: {max_quality:.3f}"
                    )
                    
                    invalid_count = sum(1 for c in chunks if not c.get('metadata', {}).get('is_valid', True))
                    if invalid_count > 0:
                        logger.warning(f"{invalid_count} chunks marked as invalid but kept for reference")
            if chunks and chunks[0]['metadata'].get('is_legal_document'):
                logger.info(f"[OK] Legal document detected - using structured chunking")
                logger.info(f"Document type: {chunks[0]['metadata'].get('document_type', 'Unknown')}")
            
            # Determine collection
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            # Extract texts and metadatas
            texts = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]
            
            # Add to vector database (lazy initialization)
            vector_service = self._get_vector_service()
            chunk_ids = vector_service.add_documents(
                collection_name=collection_name,
                texts=texts,
                metadatas=metadatas
            )
            
            logger.info(f"Added {len(chunk_ids)} chunks to collection '{collection_name}'")
            
            processing_time = time.time() - start_time
            
            return {
                "document_id": document_id,
                "filename": filename,
                "file_type": file_type,
                "file_size": file_size,
                "chunks_created": len(chunks),
                "collection_name": collection_name,
                "processing_time": processing_time,
                "chunk_ids": chunk_ids
            }
            
        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            raise
        
        finally:
            # Optionally clean up temp file (or keep for reference)
            # temp_path.unlink() if temp_path.exists() else None
            pass
    
    def preview_document_chunks(
        self,
        file: BinaryIO,
        filename: str
    ) -> Dict[str, Any]:
        """
        Preview document chunks WITHOUT saving to database
        
        This method extracts text and creates chunks for preview/editing,
        but does NOT commit to MongoDB or Vector DB yet.
        
        Args:
            file: File object
            filename: Original filename
            
        Returns:
            Dict with temp_id and chunks for editing
        """
        # Generate temporary ID
        temp_id = str(uuid.uuid4())
        file_ext = Path(filename).suffix.lower()
        file_type = file_ext.lstrip('.')
        
        # Save file temporarily
        temp_path = self.upload_dir / f"preview_{temp_id}{file_ext}"
        
        try:
            # Save uploaded file
            content = file.read()
            file_size = len(content)
            
            with open(temp_path, 'wb') as f:
                f.write(content)
            
            logger.info(f"File saved for preview: {filename} ({file_size} bytes)")
            
            # Extract text
            text = extract_text_from_file(str(temp_path))
            
            # Use intelligent document processing to create chunks
            chunks = process_document_intelligent(
                text=text,
                filename=filename,
                file_type=file_type,
                use_legal_chunking=True
            )
            
            logger.info(f"Created {len(chunks)} chunks for preview")
            
            # Format chunks for frontend
            chunk_items = []
            for i, chunk in enumerate(chunks):
                chunk_items.append({
                    "index": i,
                    "text": chunk["text"],
                    "char_count": len(chunk["text"]),
                    "metadata": chunk.get("metadata", {})
                })
            
            return {
                "temp_id": temp_id,
                "filename": filename,
                "file_type": file_type,
                "file_size": file_size,
                "total_chunks": len(chunks),
                "chunks": chunk_items
            }
            
        except Exception as e:
            logger.error(f"Error previewing document: {str(e)}")
            # Clean up temp file on error
            if temp_path.exists():
                temp_path.unlink()
            raise
    
    def save_edited_chunks(
        self,
        temp_id: str,
        filename: str,
        title: Optional[str],
        collection_name: Optional[str],
        edited_chunks: List[Dict[str, Any]],
        user_id: str
    ) -> Dict[str, Any]:
        """
        Save edited chunks to knowledge base (MongoDB + Vector DB)
        
        Args:
            temp_id: Temporary document ID from preview
            filename: Document filename
            title: Optional document title
            collection_name: Optional collection name
            edited_chunks: List of edited chunks from frontend
            user_id: User ID for tracking
            
        Returns:
            Dict with save results
        """
        start_time = time.time()
        
        # Generate final document ID
        document_id = str(uuid.uuid4())
        file_ext = Path(filename).suffix.lower()
        file_type = file_ext.lstrip('.')
        
        try:
            # Get temp file path
            temp_path = self.upload_dir / f"preview_{temp_id}{file_ext}"
            
            if not temp_path.exists():
                raise RuntimeError(f"Temporary file not found: {temp_id}")
            
            # Get file size
            file_size = temp_path.stat().st_size
            
            # Determine collection
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            # Prepare chunks with metadata
            texts = []
            metadatas = []
            
            for chunk in edited_chunks:
                # edited_chunks is a list of EditedChunk Pydantic models, not dicts
                # Access attributes directly, not with .get()
                texts.append(chunk.text)
                
                metadata = {
                    "document_id": document_id,
                    "filename": filename,
                    "file_type": file_type,
                    "file_size": file_size,
                    "chunk_index": chunk.index,
                    "total_chunks": len(edited_chunks),
                    "uploaded_at": datetime.now().isoformat(),
                    "user_id": user_id,
                    "source": "edited_upload"
                }
                
                metadatas.append(metadata)
            
            logger.info(f"Saving {len(texts)} edited chunks to collection '{collection_name}'")
            
            # Add to vector database
            vector_service = self._get_vector_service()
            chunk_ids = vector_service.add_documents(
                collection_name=collection_name,
                texts=texts,
                metadatas=metadatas
            )
            
            logger.info(f"Successfully saved {len(chunk_ids)} chunks to vector DB")
            
            # Clean up temp file
            temp_path.unlink()
            
            processing_time = time.time() - start_time
            
            return {
                "document_id": document_id,
                "filename": filename,
                "chunks_saved": len(chunk_ids),
                "collection_name": collection_name,
                "processing_time": processing_time
            }
            
        except Exception as e:
            logger.error(f"Error saving edited chunks: {str(e)}")
            raise
    
    async def search_documents(
        self,
        query: str,
        collection_name: Optional[str] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.5,
        filters: Optional[Dict[str, Any]] = None,
        enable_hybrid_search: bool = True
    ) -> Dict[str, Any]:
        """
        Search for documents using hybrid search (BM25 + Vector + Keyword Boosting)
        
        Pipeline:
        1. Vector search (semantic similarity)
        2. BM25 search (keyword matching) [if hybrid enabled]
        3. Reciprocal Rank Fusion (combine results) [if hybrid enabled]
        4. Keyword boosting (fine-tune scores)
        5. Threshold filtering & top-k selection
        
        Args:
            query: Search query
            collection_name: Collection to search in
            top_k: Number of results to return
            similarity_threshold: Minimum similarity score
            filters: Metadata filters
            enable_hybrid_search: Enable BM25 hybrid search for better accuracy
            
        Returns:
            Dict with search results
        """
        start_time = time.time()
        
        try:
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            # Step 1: Perform vector search
            # Get more results for re-ranking
            search_k = top_k * 4 if enable_hybrid_search else top_k
            
            vector_service = self._get_vector_service()
            results = vector_service.search_documents(
                collection_name=collection_name,
                query_text=query,
                n_results=search_k,
                where=filters
            )
            
            # Format vector results
            vector_results = []
            
            if results and results.get("documents"):
                for i, doc in enumerate(results["documents"]):
                    distance = results["distances"][i]
                    score = 1 - distance  # Convert distance to similarity
                    
                    # Validate and clamp score to [0.0, 1.0] range
                    score = validate_score(score)
                    
                    metadata = results["metadatas"][i] if results.get("metadatas") else {}
                    chunk_id = results["ids"][i] if results.get("ids") else f"chunk_{i}"
                    
                    vector_results.append({
                        "id": chunk_id,
                        "document_id": metadata.get("document_id", "unknown"),
                        "chunk_id": chunk_id,
                        "text": doc,
                        "score": float(score),
                        "similarity": float(score),  # Add similarity field for consistency
                        "metadata": metadata
                    })
            
            # Step 2 & 3: BM25 hybrid search (if enabled)
            if enable_hybrid_search:
                logger.info("Performing BM25 hybrid search...")
                
                # CRITICAL FIX: Index ENTIRE corpus from database, not just vector results!
                # Get ALL documents from collection for BM25 indexing
                try:
                    # Get all chunks from collection (with reasonable limit)
                    all_docs_result = vector_service.search_documents(
                        collection_name=collection_name,
                        query_text=query,
                        n_results=min(500, search_k * 3),  # Get larger corpus for BM25
                        where=filters
                    )
                    
                    # Format for BM25 indexing
                    bm25_corpus = []
                    if all_docs_result and all_docs_result.get("documents"):
                        for i, doc in enumerate(all_docs_result["documents"]):
                            distance = all_docs_result["distances"][i]
                            score = 1 - distance
                            
                            # Validate and clamp score to [0.0, 1.0] range
                            score = validate_score(score)
                            
                            metadata = all_docs_result["metadatas"][i] if all_docs_result.get("metadatas") else {}
                            chunk_id = all_docs_result["ids"][i] if all_docs_result.get("ids") else f"chunk_{i}"
                            
                            bm25_corpus.append({
                                "id": chunk_id,
                                "document_id": metadata.get("document_id", "unknown"),
                                "chunk_id": chunk_id,
                                "text": doc,
                                "score": float(score),
                                "similarity": float(score),  # Add similarity field for consistency
                                "metadata": metadata
                            })
                    
                    logger.info(f"BM25 corpus size: {len(bm25_corpus)} documents")
                    
                    # Index the full corpus
                    if bm25_corpus:
                        hybrid_search_service.index_corpus(bm25_corpus, text_field="text")
                    else:
                        logger.warning("No documents for BM25 indexing")
                        enable_hybrid_search = False
                        
                except Exception as e:
                    logger.warning(f"Failed to index BM25 corpus: {e}. Falling back to vector-only.")
                    enable_hybrid_search = False
                
                # Perform hybrid fusion
                if enable_hybrid_search and hybrid_search_service.is_indexed:
                    fused_results = hybrid_search_service.hybrid_search(
                        query=query,
                        vector_results=vector_results,
                        top_k=top_k * 2,  # Get more for keyword boosting
                        vector_weight=0.3,  # 30% vector, 70% BM25 (prioritize exact matches)
                        bm25_weight=0.7
                    )
                    
                    # Update scores from RRF
                    formatted_results = []
                    for result in fused_results:
                        # Merge fusion metadata
                        result["score"] = result.get("rrf_score", result.get("score", 0.0))
                        formatted_results.append(result)
                else:
                    formatted_results = vector_results
            else:
                formatted_results = vector_results
            
            # Step 4: Apply keyword boosting as final refinement
            for result in formatted_results:
                base_score = result["score"]
                boosted_score = self._apply_keyword_boost(
                    query=query,
                    text=result["text"],
                    metadata=result["metadata"],
                    base_score=base_score
                )
                result["original_score"] = base_score
                result["score"] = boosted_score
                
                # FALLBACK MECHANISM: Override threshold for high BM25 scores
                # If BM25 found a strong match but vector similarity is low, trust BM25
                fusion_meta = result.get("fusion_metadata", {})
                bm25_score = fusion_meta.get("bm25_score") if fusion_meta else None
                bm25_rank = fusion_meta.get("bm25_rank") if fusion_meta else None
                
                # If BM25 score is high (>5.0) and rank is top 3, force include even if below threshold
                if bm25_score is not None and bm25_score > 5.0 and bm25_rank and bm25_rank <= 3:
                    if result["score"] < similarity_threshold:
                        logger.info(
                            f"FALLBACK: Including result despite low similarity "
                            f"(score={result['score']:.4f}, BM25={bm25_score:.2f}, rank={bm25_rank})"
                        )
                        # Boost score to at least threshold
                        result["score"] = max(result["score"], similarity_threshold + 0.05)
                        result["fallback_boosted"] = True
            
            # Step 5: Filter by threshold and sort
            formatted_results = [
                r for r in formatted_results 
                if r["score"] >= similarity_threshold
            ]
            
            formatted_results.sort(key=lambda x: x["score"], reverse=True)
            formatted_results = formatted_results[:top_k]
            
            # Log results
            for i, result in enumerate(formatted_results):
                logger.info(
                    f"Result {i}: score={result['score']:.4f}, "
                    f"original={result.get('original_score', 0):.4f}, "
                    f"threshold={similarity_threshold}"
                )
            
            search_time = time.time() - start_time
            
            return {
                "query": query,
                "results": formatted_results,
                "total_results": len(formatted_results),
                "search_time": search_time,
                "hybrid_search_enabled": enable_hybrid_search
            }
            
        except Exception as e:
            logger.error(f"Error searching documents: {str(e)}")
            raise
    
    def _apply_keyword_boost(
        self,
        query: str,
        text: str,
        metadata: Dict[str, Any],
        base_score: float
    ) -> float:
        """
        Apply keyword-based boosting to improve retrieval accuracy (SUPER AGGRESSIVE)
        
        Strategy:
        1. Exact keyword match in text: +20% boost (increased)
        2. Keyword in Pasal/Ayat/BAB metadata: +15% boost (increased)
        3. Acronym exact match (PDH, PSL, etc): +35% boost (NEW!)
        4. Multiple keyword matches: accumulative boost (max +60%)
        
        Args:
            query: User query
            text: Document text
            metadata: Document metadata
            base_score: Original vector similarity score
            
        Returns:
            Boosted score (capped at 1.0)
        """
        boost = 0.0
        query_lower = query.lower()
        text_lower = text.lower()
        
        # Extract keywords from query (remove common words)
        stop_words = {'apa', 'yang', 'di', 'pada', 'untuk', 'dari', 'dengan', 'adalah', 'oleh', 'dalam', 'ke', 'dan', 'atau', 'itu'}
        keywords = [word for word in query_lower.split() if word not in stop_words and len(word) > 2]
        
        # Count query length (for ULTRA-AGGRESSIVE boosting on very short queries)
        query_word_count = len(query.split())
        is_very_short = query_word_count <= 3
        
        # SPBE-focused ACRONYM EXACT MATCHES (case insensitive)
        acronyms = {
            # SPBE Core
            'spbe': ['sistem pemerintahan berbasis elektronik', 'spbe'],
            'arsitektur': ['arsitektur spbe', 'arsitektur', 'kerangka arsitektur'],
            'interoperabilitas': ['interoperabilitas', 'interoperable', 'keterhubungan sistem'],
            
            # Government Entities
            'kominfo': ['kementerian komunikasi dan informatika', 'kominfo'],
            'menpanrb': ['menteri pendayagunaan aparatur negara', 'menpanrb', 'kemenpan rb'],
            'bssn': ['badan siber dan sandi negara', 'bssn'],
            
            # Technical Terms
            'tik': ['teknologi informasi dan komunikasi', 'tik'],
            'pse': ['penyelenggara sistem elektronik', 'pse'],
            'tte': ['tanda tangan elektronik', 'tte'],
            'pki': ['public key infrastructure', 'pki', 'infrastruktur kunci publik'],
            'api': ['application programming interface', 'api', 'antarmuka pemrograman'],
            'sso': ['single sign-on', 'sso', 'masuk tunggal'],
            
            # SPBE Components
            'ppid': ['pejabat pengelola informasi dan dokumentasi', 'ppid'],
            'spi': ['sistem pengendalian intern', 'spi'],
            'oss': ['online single submission', 'oss', 'sistem perizinan berusaha'],
            
            # Legacy (backward compat)
            'csirt': ['computer security incident response team', 'csirt', 'tim tanggap insiden'],
            'cert': ['computer emergency response team', 'cert'],
        }
        
        for acronym, full_forms in acronyms.items():
            if acronym in query_lower:
                # Check if document mentions the full form or acronym
                for form in full_forms:
                    if form in text_lower:
                        boost += 0.35  # HUGE boost for acronym match!
                        logger.info(f"[ACRONYM MATCH] '{acronym}' -> '{form}' found in text: +35% boost!")
                        break
        
        # Boost 1: Exact keyword matches in text (ULTRA-AGGRESSIVE for very short queries)
        keyword_matches = 0
        for keyword in keywords:
            if keyword in text_lower:
                keyword_matches += 1
        
        if keyword_matches > 0:
            if is_very_short:
                # ULTRA-AGGRESSIVE for ≤3 word queries: 1 match = 30%, 2+ = 40%
                text_boost = min(0.30 + (keyword_matches * 0.10), 0.50)
                logger.info(f"[ULTRA-SHORT QUERY] {keyword_matches} matches, text boost: +{text_boost:.2%}")
            else:
                # Normal boost: 1 match = 15%, 2 = 20%, 3+ = 25%
                text_boost = min(0.10 + (keyword_matches * 0.05), 0.25)
                logger.debug(f"Keyword matches: {keyword_matches}, text boost: +{text_boost:.2%}")
            boost += text_boost
        
        # Boost 2: Keywords in structural metadata (Pasal, BAB, etc.)
        pasal = metadata.get('pasal', '').lower()
        bab = metadata.get('bab', '').lower()
        ayat = metadata.get('ayat', '').lower()
        
        metadata_text = f"{pasal} {bab} {ayat}"
        metadata_matches = sum(1 for keyword in keywords if keyword in metadata_text)
        
        if metadata_matches > 0:
            metadata_boost = min(metadata_matches * 0.10, 0.15)
            boost += metadata_boost
            logger.debug(f"Metadata matches: {metadata_matches}, boost: +{metadata_boost:.2%}")
        
        # Boost 3: Special patterns (days of week, numbers, specific terms)
        # AGGRESSIVE BOOSTING for day-specific queries
        special_patterns = {
            'senin': ['senin', 'monday'],
            'selasa': ['selasa', 'tuesday'],
            'rabu': ['rabu', 'wednesday'],
            'kamis': ['kamis', 'thursday'],
            'jumat': ['jumat', 'friday'],
            'sabtu': ['sabtu', 'saturday'],
            'minggu': ['minggu', 'sunday']
        }
        
        for pattern, variations in special_patterns.items():
            if pattern in query_lower:
                for variation in variations:
                    if variation in text_lower:
                        boost += 0.35  # VERY significant boost for day-specific queries
                        logger.info(f"[MATCH] Special pattern match '{pattern}': +35% boost!")
                        break
        
        # Cap total boost - ULTRA-AGGRESSIVE for very short queries
        if is_very_short:
            boost = min(boost, 0.80)  # 80% max boost for ≤3 word queries!
            logger.info(f"[ULTRA-SHORT QUERY] Total boost capped at 80%: actual={boost:.2%}")
        else:
            boost = min(boost, 0.70)  # 70% for normal queries
        
        boosted_score = min(base_score + boost, 1.0)
        
        if boost > 0:
            logger.info(f"Keyword boosting: {base_score:.4f} -> {boosted_score:.4f} (+{boost:.2%})")
        
        return boosted_score
    
    def list_documents(
        self,
        collection_name: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        List all documents in a collection
        
        Args:
            collection_name: Collection to list from
            page: Page number
            page_size: Items per page
            
        Returns:
            Dict with document list
        """
        try:
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            # Get all documents from collection (lazy initialization)
            vector_service = self._get_vector_service()
            collection = vector_service.get_or_create_collection(collection_name)
            
            if not collection:
                return {
                    "documents": [],
                    "total": 0,
                    "page": page,
                    "page_size": page_size
                }
            
            # Get collection data
            data = collection.get()
            
            # Group by document_id
            documents_dict = {}
            
            if data and data.get("metadatas"):
                for metadata in data["metadatas"]:
                    doc_id = metadata.get("document_id")
                    if doc_id and doc_id not in documents_dict:
                        documents_dict[doc_id] = {
                            "document_id": doc_id,
                            "filename": metadata.get("filename", "Unknown"),
                            "file_type": metadata.get("file_type", "unknown"),
                            "file_size": metadata.get("file_size", 0),
                            "chunks_count": 1,
                            "collection_name": collection_name,
                            "uploaded_at": metadata.get("uploaded_at", datetime.now().isoformat()),
                            "metadata": metadata
                        }
                    elif doc_id:
                        documents_dict[doc_id]["chunks_count"] += 1
            
            # Convert to list
            documents = list(documents_dict.values())
            
            # Sort by uploaded_at (newest first)
            documents.sort(key=lambda x: x.get("uploaded_at", ""), reverse=True)
            
            # Pagination
            total = len(documents)
            start_idx = (page - 1) * page_size
            end_idx = start_idx + page_size
            paginated_docs = documents[start_idx:end_idx]
            
            return {
                "documents": paginated_docs,
                "total": total,
                "page": page,
                "page_size": page_size
            }
            
        except Exception as e:
            logger.error(f"Error listing documents: {str(e)}")
            raise
    
    def get_document_details(
        self,
        document_id: str,
        collection_name: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific document
        
        Args:
            document_id: Document ID
            collection_name: Collection name
            
        Returns:
            Dict with document details or None
        """
        try:
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            vector_service = self._get_vector_service()
            collection = vector_service.get_or_create_collection(collection_name)
            
            if not collection:
                return None
            
            # Get all data
            data = collection.get(where={"document_id": document_id})
            
            if not data or not data.get("metadatas"):
                return None
            
            # Get document metadata from first chunk
            first_metadata = data["metadatas"][0]
            
            # Collect all chunks
            chunks = []
            for i in range(len(data["ids"])):
                chunks.append({
                    "chunk_id": data["ids"][i],
                    "text": data["documents"][i] if data.get("documents") else "",
                    "metadata": data["metadatas"][i] if data.get("metadatas") else {}
                })
            
            return {
                "document_id": document_id,
                "filename": first_metadata.get("filename", "Unknown"),
                "file_type": first_metadata.get("file_type", "unknown"),
                "file_size": first_metadata.get("file_size", 0),
                "chunks_count": len(chunks),
                "collection_name": collection_name,
                "uploaded_at": first_metadata.get("uploaded_at", datetime.now().isoformat()),
                "chunks": chunks,
                "metadata": first_metadata
            }
            
        except Exception as e:
            logger.error(f"Error getting document details: {str(e)}")
            raise
    
    def delete_document(
        self,
        document_id: str,
        collection_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Delete a document and all its chunks
        
        Args:
            document_id: Document ID
            collection_name: Collection name
            
        Returns:
            Dict with deletion results
        """
        try:
            if not collection_name:
                collection_name = settings.CHROMA_COLLECTION_NAME
            
            vector_service = self._get_vector_service()
            collection = vector_service.get_or_create_collection(collection_name)
            
            if not collection:
                raise ValueError(f"Collection '{collection_name}' not found")
            
            # Get all chunk IDs for this document
            data = collection.get(where={"document_id": document_id})
            
            if not data or not data.get("ids"):
                return {
                    "document_id": document_id,
                    "chunks_deleted": 0,
                    "message": "Document not found"
                }
            
            chunk_ids = data["ids"]
            
            # Delete chunks from vector database
            vector_service.delete_documents(
                collection_name=collection_name,
                ids=chunk_ids  # Use 'ids' parameter, not 'document_ids'
            )
            
            # Delete temp file if exists
            temp_files = list(self.upload_dir.glob(f"{document_id}.*"))
            for temp_file in temp_files:
                temp_file.unlink()
            
            logger.info(f"Deleted document {document_id} ({len(chunk_ids)} chunks)")
            
            return {
                "document_id": document_id,
                "chunks_deleted": len(chunk_ids),
                "message": f"Document deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting document: {str(e)}")
            raise
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """
        List all collections
        
        Returns:
            List of collection information
        """
        try:
            vector_service = self._get_vector_service()
            collections_info = vector_service.list_collections()
            return collections_info
            
        except Exception as e:
            logger.error(f"Error listing collections: {str(e)}")
            raise


# Global service instance
document_service = DocumentService()
