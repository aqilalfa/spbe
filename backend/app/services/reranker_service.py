"""
Reranker Service
Uses CrossEncoder for final ranking of retrieved documents
"""

import logging
import numpy as np
from typing import List, Dict, Any
from sentence_transformers import CrossEncoder

logger = logging.getLogger(__name__)


class RerankerService:
    """
    CrossEncoder-based reranker for improving retrieval precision
    
    After hybrid search (vector + BM25), this service reranks the top candidates
    using a more powerful CrossEncoder model that evaluates query-document pairs.
    
    Benefits:
    - 10-20% improvement in retrieval precision
    - Better handling of semantic nuances
    - Filters out false positives from initial retrieval
    
    Model: BAAI/bge-reranker-v2-m3
    - Multilingual support (including Indonesian)
    - SOTA performance on reranking tasks
    - Fast inference (~50ms per query on CPU)
    """
    
    def __init__(self, model_name: str = 'cross-encoder/ms-marco-MiniLM-L6-v2'):
        """
        Initialize reranker with CrossEncoder model
        
        Args:
            model_name: HuggingFace model name
                Default: cross-encoder/ms-marco-MiniLM-L6-v2 (lightweight, fast)
                Alternative: BAAI/bge-reranker-v2-m3 (better accuracy, multilingual)
        
        Note: Using ms-marco-MiniLM as default for faster loading.
        Change to BAAI/bge-reranker-v2-m3 for better accuracy with Indonesian text.
        """
        try:
            logger.info(f"Loading CrossEncoder model: {model_name}")
            self.model = CrossEncoder(model_name)
            self.model_name = model_name
            logger.info(f"CrossEncoder model loaded successfully: {model_name}")
        except Exception as e:
            logger.error(f"Failed to load CrossEncoder model: {e}")
            logger.warning("Reranker will be disabled. Falling back to hybrid search results.")
            self.model = None
            self.model_name = None
    
    def is_available(self) -> bool:
        """Check if reranker model is available"""
        return self.model is not None
    
    def _normalize_score_sigmoid(self, logit_score: float) -> float:
        """
        DEPRECATED: Sigmoid normalization (causes inflated scores)
        
        Problem: Sigmoid compresses scores into 0.5-1.0 range,
        making all documents look "good" even if mediocre.
        
        Use _normalize_score_minmax() instead for better score distribution.
        """
        try:
            # Sigmoid normalization
            normalized = 1.0 / (1.0 + np.exp(-float(logit_score)))
            return float(normalized)
        except (OverflowError, ValueError) as e:
            # Handle extreme values
            logger.warning(f"Score normalization overflow for logit={logit_score}, using fallback")
            if logit_score > 0:
                return 0.99  # Very high score
            else:
                return 0.01  # Very low score
    
    def _normalize_score_minmax(
        self,
        logit_score: float,
        all_logits: List[float]
    ) -> float:
        """
        Normalize CrossEncoder logit scores using Min-Max normalization
        
        This spreads scores across the full 0-1 range, making it easier to
        distinguish between top and mediocre documents.
        
        Formula: (score - min) / (max - min)
        
        Benefits:
        - Top document always scores 1.0 (100%)
        - Bottom document always scores 0.0 (0%)
        - Clear separation between good and bad matches
        - More intuitive for users
        
        Args:
            logit_score: Raw CrossEncoder logit score for this document
            all_logits: All logit scores in the batch (for min/max calculation)
            
        Returns:
            Normalized score in [0, 1] range
            
        Example:
            all_logits = [3.2, 1.8, 0.5, -0.8, -2.1]
            
            Score for 3.2:  (3.2 - (-2.1)) / (3.2 - (-2.1)) = 1.00 ✅
            Score for 1.8:  (1.8 - (-2.1)) / (3.2 - (-2.1)) = 0.74 ✅
            Score for 0.5:  (0.5 - (-2.1)) / (3.2 - (-2.1)) = 0.49 ✅
            Score for -0.8: (-0.8 - (-2.1)) / (3.2 - (-2.1)) = 0.25 ✅
            Score for -2.1: (-2.1 - (-2.1)) / (3.2 - (-2.1)) = 0.00 ✅
        """
        if not all_logits:
            logger.warning("No logits provided for min-max normalization, using sigmoid fallback")
            return self._normalize_score_sigmoid(logit_score)
        
        min_logit = float(min(all_logits))
        max_logit = float(max(all_logits))
        
        # If all scores are the same, return 0.5 (neutral)
        if max_logit == min_logit:
            logger.debug("All logit scores are identical, returning 0.5")
            return 0.5
        
        # Min-Max normalization
        normalized = (float(logit_score) - min_logit) / (max_logit - min_logit)
        
        # Clamp to [0, 1] range (safety check)
        normalized = max(0.0, min(1.0, normalized))
        
        return float(normalized)
    
    def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5,
        return_scores: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Rerank documents using CrossEncoder
        
        Args:
            query: User query
            documents: List of retrieved documents with text
            top_k: Number of top documents to return after reranking
            return_scores: Whether to include reranker scores in results
            
        Returns:
            Reranked list of documents (top_k), sorted by relevance
        """
        if not self.is_available():
            logger.warning("Reranker not available, returning original documents")
            return documents[:top_k]
        
        if not documents:
            logger.warning("No documents to rerank")
            return []
        
        try:
            # Extract texts from documents
            texts = [doc.get('text', '') for doc in documents]
            
            # Create query-document pairs for CrossEncoder
            pairs = [[query, text] for text in texts]
            
            # Get reranker scores
            logger.info(f"Reranking {len(documents)} documents with CrossEncoder...")
            scores = self.model.predict(pairs)
            
            # Convert to list for min-max calculation
            all_logits = [float(score) for score in scores]
            
            # Combine documents with scores
            scored_docs = []
            query_lower = query.lower()
            definition_intent_markers = (
                "definisi",
                "pengertian",
                "apa itu",
                "apa definisi",
                "apa yang dimaksud",
            )
            is_definition_query = any(marker in query_lower for marker in definition_intent_markers)

            definition_keywords = (
                "definisi",
                "pengertian",
                "yang dimaksud",
                "merujuk",
                "adalah",
                "dimaknai",
            )

            for doc, score in zip(documents, scores):
                doc_copy = doc.copy()
                
                # Store original scores
                if 'original_score' not in doc_copy:
                    doc_copy['original_score'] = doc_copy.get('score', doc_copy.get('rrf_score', 0.0))
                
                # Store raw logit score (for debugging)
                raw_logit = float(score)
                doc_copy['reranker_logit'] = raw_logit
                
                # UPDATED: Use Min-Max normalization instead of sigmoid
                # This spreads scores across full 0-1 range for better clarity
                normalized_score = self._normalize_score_minmax(raw_logit, all_logits)
                
                # CRITICAL: Clamp to ensure valid range [0.0, 1.0]
                normalized_score = max(0.0, min(1.0, normalized_score))
                
                doc_copy['reranker_score'] = normalized_score
                
                # Update main score to normalized reranker score (reranker is most accurate)
                doc_copy['score'] = normalized_score
                doc_copy['similarity'] = normalized_score
                
                # Add reranking metadata
                if 'metadata' not in doc_copy:
                    doc_copy['metadata'] = {}
                doc_copy['metadata']['reranked'] = True
                doc_copy['metadata']['reranker_model'] = self.model_name
                doc_copy['metadata']['normalization'] = 'minmax'  # UPDATED from 'sigmoid'

                if is_definition_query:
                    text_lower = doc_copy.get('text', '').lower()

                    keyword_hits = sum(1 for kw in definition_keywords if kw in text_lower)
                    unique_hits = len({kw for kw in definition_keywords if kw in text_lower})

                    definition_signal = 0.0
                    if keyword_hits:
                        definition_signal += min(0.6, 0.12 * unique_hits)

                    if "yang dimaksud" in text_lower:
                        definition_signal += 0.10
                    if "adalah" in text_lower:
                        definition_signal += 0.05

                    definition_signal = max(0.0, min(1.0, definition_signal))
                    doc_copy['metadata']['definition_signal'] = round(definition_signal, 3)

                    combined_score = (doc_copy['reranker_score'] * 0.8) + (definition_signal * 0.2)
                    doc_copy['reranker_score'] = combined_score
                    doc_copy['score'] = combined_score
                
                scored_docs.append(doc_copy)
            
            # Sort by reranker score (descending)
            reranked = sorted(scored_docs, key=lambda x: x['reranker_score'], reverse=True)
            
            # Take top_k
            top_results = reranked[:top_k]
            
            # Log reranking results
            if top_results:
                logger.info(f"Reranking complete. Top score: {top_results[0]['reranker_score']:.4f}")
                logger.debug(f"Top 3 reranker scores: {[doc['reranker_score'] for doc in top_results[:3]]}")
            
            return top_results
        
        except Exception as e:
            logger.error(f"Error during reranking: {e}")
            logger.warning("Falling back to original document order")
            return documents[:top_k]
    
    def rerank_with_threshold(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_k: int = 5,
        score_threshold: float = 0.0
    ) -> List[Dict[str, Any]]:
        """
        Rerank documents and filter by minimum reranker score
        
        Args:
            query: User query
            documents: List of retrieved documents
            top_k: Maximum number of documents to return
            score_threshold: Minimum reranker score to include document
            
        Returns:
            Reranked and filtered documents
        """
        reranked = self.rerank(query, documents, top_k=len(documents))
        
        # Filter by threshold
        filtered = [doc for doc in reranked if doc.get('reranker_score', 0.0) >= score_threshold]
        
        # Take top_k after filtering
        result = filtered[:top_k]
        
        logger.info(f"Reranked {len(documents)} docs → {len(filtered)} passed threshold → {len(result)} returned")
        
        return result
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get reranker model information"""
        return {
            "model_name": self.model_name,
            "is_available": self.is_available(),
            "model_type": "CrossEncoder",
            "recommended_alternative": "BAAI/bge-reranker-v2-m3"
        }


# Global instance
# Using lightweight model for faster loading
# Change to 'BAAI/bge-reranker-v2-m3' for better accuracy with Indonesian text
reranker_service = RerankerService(model_name='cross-encoder/ms-marco-MiniLM-L6-v2')

