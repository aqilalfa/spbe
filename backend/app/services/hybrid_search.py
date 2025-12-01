"""
Hybrid Search Service
Combines BM25 keyword search with vector semantic search for optimal retrieval
"""

import logging
import re
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi
import numpy as np
from app.utils.score_normalizer import normalize_rrf_score, validate_score

logger = logging.getLogger(__name__)


class HybridSearchService:
    """
    Hybrid search combining BM25 (keyword) and vector (semantic) search
    
    Benefits:
    - BM25: Perfect for exact matches, legal references (Pasal X, Ayat Y)
    - Vector: Captures semantic meaning and context
    - Fusion: Best of both worlds!
    
    Research shows 15-25% improvement over vector-only search for structured documents.
    """
    
    def __init__(self):
        """Initialize hybrid search service"""
        self.bm25_index = None
        self.corpus_documents = []
        self.corpus_ids = []
        self.tokenized_corpus = []
        self.is_indexed = False
    
    def index_corpus(
        self, 
        documents: List[Dict[str, Any]],
        text_field: str = "text"
    ) -> None:
        """
        Build BM25 index from corpus
        
        Args:
            documents: List of documents with text and metadata
            text_field: Field name containing text to index
        """
        try:
            logger.info(f"Building BM25 index for {len(documents)} documents...")
            
            # Reset state
            self.corpus_documents = []
            self.corpus_ids = []
            self.tokenized_corpus = []
            
            # Extract and tokenize documents
            for doc in documents:
                text = doc.get(text_field, "")
                if not text:
                    continue
                
                # Store original doc and ID
                self.corpus_documents.append(doc)
                self.corpus_ids.append(doc.get("id", ""))
                
                # Tokenize for BM25
                tokens = self._tokenize(text)
                self.tokenized_corpus.append(tokens)
            
            # Build BM25 index
            if self.tokenized_corpus:
                self.bm25_index = BM25Okapi(self.tokenized_corpus)
                self.is_indexed = True
                logger.info(f"BM25 index built successfully: {len(self.tokenized_corpus)} documents indexed")
            else:
                logger.warning("No documents to index in BM25")
                self.is_indexed = False
        
        except Exception as e:
            logger.error(f"Error building BM25 index: {e}")
            self.is_indexed = False
            raise
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text for BM25 with legal document awareness
        
        Special handling:
        - Preserve "Pasal X", "Ayat Y" as single tokens
        - Keep numbers intact
        - Smart lowercasing
        - Indonesian language support
        - Preserve acronyms
        """
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Preserve important multi-word patterns
        # "Pasal 6" -> "pasal_6"
        text = re.sub(r'\b(pasal|ayat|bab|bagian|huruf)\s+(\d+)', r'\1_\2', text, flags=re.IGNORECASE)
        
        # Preserve multi-word legal terms as single tokens
        legal_phrases = [
            r'pakaian dinas harian',
            r'pakaian sipil lengkap',
            r'pakaian dinas lapangan',
            r'kemeja safari',
            r'celana panjang',
            r'rok panjang',
            r'ikat pinggang',
            r'biro hukum',
            r'tim tanggap insiden',
            r'computer security incident response team',
            r'public key infrastructure'
        ]
        for phrase in legal_phrases:
            # Replace spaces with underscores
            pattern = r'\b' + phrase.replace(' ', r'\s+') + r'\b'
            replacement = phrase.replace(' ', '_')
            text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
        
        # Lowercase
        text = text.lower()
        
        # Split on whitespace and punctuation (but preserve underscores from above)
        tokens = re.findall(r'\b[\w_]+\b', text)
        
        # Remove very short tokens (except numbers and known acronyms)
        known_acronyms = {'pdh', 'psl', 'pdu', 'pdl', 'ca', 'pki', 'csirt', 'cert', 'blpid', 'bssn'}
        tokens = [
            t for t in tokens 
            if len(t) > 1 or t.isdigit() or t in known_acronyms
        ]
        
        # Add stemmed versions for common Indonesian words (simple stemming)
        expanded_tokens = tokens.copy()
        for token in tokens:
            # Remove common Indonesian suffixes for better matching
            if len(token) > 5:
                # Remove -kan, -an, -nya
                if token.endswith('kan'):
                    expanded_tokens.append(token[:-3])
                elif token.endswith('an'):
                    expanded_tokens.append(token[:-2])
                elif token.endswith('nya'):
                    expanded_tokens.append(token[:-3])
        
        return expanded_tokens
    
    def bm25_search(
        self, 
        query: str, 
        top_k: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Perform BM25 keyword search
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of documents with BM25 scores
        """
        if not self.is_indexed or not self.bm25_index:
            logger.warning("BM25 index not built, returning empty results")
            return []
        
        try:
            # Tokenize query
            query_tokens = self._tokenize(query)
            
            if not query_tokens:
                logger.warning("Empty query after tokenization")
                return []
            
            # Get BM25 scores
            scores = self.bm25_index.get_scores(query_tokens)
            
            # Get top-k indices
            top_indices = np.argsort(scores)[::-1][:top_k]
            
            # Build results
            results = []
            for idx in top_indices:
                if scores[idx] > 0:  # Only include documents with non-zero scores
                    doc = self.corpus_documents[idx].copy()
                    doc['bm25_score'] = float(scores[idx])
                    doc['search_type'] = 'bm25'
                    results.append(doc)
            
            logger.info(f"BM25 search returned {len(results)} results (top score: {results[0]['bm25_score']:.3f})")
            return results
        
        except Exception as e:
            logger.error(f"Error in BM25 search: {e}")
            return []
    
    def reciprocal_rank_fusion(
        self,
        vector_results: List[Dict[str, Any]],
        bm25_results: List[Dict[str, Any]],
        k: int = 60,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Combine vector and BM25 results using Reciprocal Rank Fusion (RRF)
        
        RRF Formula:
            RRF(d) = vector_weight * Σ 1/(k + rank_vector(d)) + 
                     bm25_weight * Σ 1/(k + rank_bm25(d))
        
        Args:
            vector_results: Results from vector search
            bm25_results: Results from BM25 search
            k: RRF constant (typically 60)
            vector_weight: Weight for vector results (default 0.6)
            bm25_weight: Weight for BM25 results (default 0.4)
            top_k: Number of final results
            
        Returns:
            Fused and ranked results
        """
        try:
            # Build lookup for document IDs to results
            doc_scores = {}
            doc_data = {}
            
            # Process vector results
            for rank, doc in enumerate(vector_results, start=1):
                doc_id = self._get_doc_id(doc)
                rrf_score = vector_weight / (k + rank)
                
                if doc_id not in doc_scores:
                    doc_scores[doc_id] = 0.0
                    doc_data[doc_id] = doc
                
                doc_scores[doc_id] += rrf_score
                
                # Store original scores
                if 'fusion_metadata' not in doc_data[doc_id]:
                    doc_data[doc_id]['fusion_metadata'] = {
                        'vector_rank': None,
                        'bm25_rank': None,
                        'vector_score': None,
                        'bm25_score': None
                    }
                
                doc_data[doc_id]['fusion_metadata']['vector_rank'] = rank
                doc_data[doc_id]['fusion_metadata']['vector_score'] = doc.get('score', doc.get('similarity', 0.0))
            
            # Process BM25 results
            for rank, doc in enumerate(bm25_results, start=1):
                doc_id = self._get_doc_id(doc)
                rrf_score = bm25_weight / (k + rank)
                
                if doc_id not in doc_scores:
                    doc_scores[doc_id] = 0.0
                    doc_data[doc_id] = doc
                
                doc_scores[doc_id] += rrf_score
                
                # Store original scores
                if 'fusion_metadata' not in doc_data[doc_id]:
                    doc_data[doc_id]['fusion_metadata'] = {
                        'vector_rank': None,
                        'bm25_rank': None,
                        'vector_score': None,
                        'bm25_score': None
                    }
                
                doc_data[doc_id]['fusion_metadata']['bm25_rank'] = rank
                doc_data[doc_id]['fusion_metadata']['bm25_score'] = doc.get('bm25_score', 0.0)
            
            # Sort by RRF score
            sorted_docs = sorted(
                doc_scores.items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_k]
            
            # Extract all RRF scores for normalization
            all_rrf_scores = [rrf_score for _, rrf_score in sorted_docs]
            
            # Build final results with normalized scores
            results = []
            for doc_id, rrf_score in sorted_docs:
                doc = doc_data[doc_id].copy()
                
                # Normalize RRF score to [0.0, 1.0] range for better interpretability
                normalized_rrf = normalize_rrf_score(rrf_score, all_rrf_scores)
                doc['rrf_score'] = normalized_rrf
                
                # Update main score to normalized RRF if it's better than existing score
                existing_score = doc.get('score', doc.get('similarity', 0.0))
                existing_score = validate_score(existing_score)
                if normalized_rrf > existing_score:
                    doc['score'] = normalized_rrf
                    doc['similarity'] = normalized_rrf
                
                doc['search_type'] = 'hybrid'
                results.append(doc)
            
            # Log fusion stats
            vector_only = sum(1 for d in results if d['fusion_metadata']['bm25_rank'] is None)
            bm25_only = sum(1 for d in results if d['fusion_metadata']['vector_rank'] is None)
            both = len(results) - vector_only - bm25_only
            
            logger.info(f"Hybrid fusion complete: {len(results)} results")
            logger.info(f"  - Vector only: {vector_only}")
            logger.info(f"  - BM25 only: {bm25_only}")
            logger.info(f"  - Both: {both}")
            
            return results
        
        except Exception as e:
            logger.error(f"Error in reciprocal rank fusion: {e}")
            # Fallback to vector results
            logger.warning("Falling back to vector-only results")
            return vector_results[:top_k]
    
    def _get_doc_id(self, doc: Dict[str, Any]) -> str:
        """
        Get unique document ID
        
        Tries multiple fields to find a unique identifier
        """
        # Try various ID fields
        for field in ['id', 'chunk_id', '_id', 'document_id']:
            if field in doc and doc[field]:
                return str(doc[field])
        
        # Fallback: hash of text
        text = doc.get('text', '')
        return str(hash(text))
    
    def hybrid_search(
        self,
        query: str,
        vector_results: List[Dict[str, Any]],
        top_k: int = 10,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4
    ) -> List[Dict[str, Any]]:
        """
        Convenience method: Perform BM25 search and fuse with vector results
        
        Args:
            query: Search query
            vector_results: Pre-computed vector search results
            top_k: Number of final results
            vector_weight: Weight for vector results (0.0-1.0)
            bm25_weight: Weight for BM25 results (0.0-1.0)
            
        Returns:
            Fused hybrid search results
        """
        if not self.is_indexed:
            logger.warning("BM25 index not built, returning vector-only results")
            return vector_results[:top_k]
        
        # Perform BM25 search
        bm25_results = self.bm25_search(query, top_k=top_k * 2)
        
        # Fuse results
        hybrid_results = self.reciprocal_rank_fusion(
            vector_results=vector_results,
            bm25_results=bm25_results,
            vector_weight=vector_weight,
            bm25_weight=bm25_weight,
            top_k=top_k
        )
        
        return hybrid_results
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get indexing statistics
        """
        return {
            "is_indexed": self.is_indexed,
            "num_documents": len(self.corpus_documents),
            "avg_doc_length": np.mean([len(tokens) for tokens in self.tokenized_corpus]) if self.tokenized_corpus else 0,
            "index_size_mb": len(str(self.tokenized_corpus).encode()) / (1024 * 1024) if self.tokenized_corpus else 0
        }


# Global instance
hybrid_search_service = HybridSearchService()

