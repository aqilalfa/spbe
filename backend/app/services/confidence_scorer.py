"""
Confidence Scoring Service
Calculates confidence score for RAG answers to reduce false positives
Enhanced with citation validation and contradiction detection
"""

import re
import logging
from typing import List, Dict, Any, Optional
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)


class ConfidenceScorer:
    """
    Calculate confidence score for RAG answers
    
    Multi-factor scoring:
    1. Top chunk similarity (40%)
    2. Chunk consensus (30%)
    3. Query-Answer semantic similarity (20%)
    4. Keyword coverage (10%)
    """
    
    # Confidence thresholds - BALANCED for better user experience
    # Lowered to prevent rejecting valid answers that just lack citations
    VERY_LOW_THRESHOLD = 0.20  # Lowered - allow answers with low but valid confidence
    LOW_THRESHOLD = 0.50       # Lowered - more permissive
    MEDIUM_THRESHOLD = 0.70    # Lowered - more permissive
    
    def __init__(self):
        """Initialize confidence scorer"""
        self.embedding_service = embedding_service
    
    def calculate_confidence(
        self,
        query: str,
        chunks: List[Dict[str, Any]],
        answer: str,
        intent: Optional[str] = None  # Add intent parameter
    ) -> Dict[str, Any]:
        """
        Calculate confidence score for answer
        
        Args:
            query: User query
            chunks: Retrieved chunks with scores
            answer: Generated answer
            
        Returns:
            Dict with confidence score, label, and breakdown
        """
        if not chunks:
            return {
                "confidence": 0.0,
                "label": "very_low",
                "breakdown": {
                    "top_similarity": 0.0,
                    "consensus": 0.0,
                    "query_answer_similarity": 0.0,
                    "keyword_coverage": 0.0
                },
                "should_answer": False,
                "message": "No relevant documents found"
            }
        
        # Factor 1: Top chunk similarity (40%)
        top_similarity = self._get_top_similarity(chunks)
        factor1 = 0.4 * top_similarity
        
        # Factor 2: Chunk consensus (30%)
        consensus = self._calculate_consensus(chunks)
        factor2 = 0.3 * consensus
        
        # Factor 3: Query-Answer semantic similarity (20%)
        qa_similarity = self._calculate_qa_similarity(query, answer)
        factor3 = 0.2 * qa_similarity
        
        # Factor 4: Keyword coverage (10%)
        keyword_coverage = self._calculate_keyword_coverage(query, answer)
        factor4 = 0.1 * keyword_coverage
        
        # Total confidence
        confidence = factor1 + factor2 + factor3 + factor4
        
        # Apply penalties (pass intent to skip citation penalty for definition questions)
        confidence = self._apply_penalties(answer, confidence, intent=intent)
        
        # Get label and decision
        label = self._get_confidence_label(confidence)
        should_answer = self._should_answer(confidence)
        
        breakdown = {
            "top_similarity": round(top_similarity, 3),
            "consensus": round(consensus, 3),
            "query_answer_similarity": round(qa_similarity, 3),
            "keyword_coverage": round(keyword_coverage, 3)
        }
        
        logger.info(f"Confidence: {confidence:.2%} ({label}) - Should answer: {should_answer}")
        logger.debug(f"Breakdown: {breakdown}")
        
        return {
            "confidence": round(confidence, 3),
            "label": label,
            "breakdown": breakdown,
            "should_answer": should_answer,
            "message": self._get_confidence_message(label)
        }
    
    def apply_agent_penalties(
        self,
        confidence: float,
        agent_results: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply additional penalties based on agent analysis
        
        This should be called AFTER calculate_confidence() to incorporate
        citation validation and contradiction detection results.
        
        Args:
            confidence: Base confidence score (0-1)
            agent_results: Results from agent_coordinator.coordinate()
            
        Returns:
            Updated confidence score with agent penalties applied
        """
        if not agent_results or 'agent_results' not in agent_results:
            return {
                'confidence': confidence,
                'agent_penalties': {},
                'total_agent_penalty': 0.0
            }
        
        agent_data = agent_results.get('agent_results', {})
        penalties = {}
        total_penalty = 0.0
        
        # Penalty 1: Hallucinated Citations (CRITICAL)
        citation_result = agent_data.get('citation')
        if citation_result:
            hallucinated = citation_result.get('hallucinated_citations', [])
            if hallucinated:
                hallucinated_count = len(hallucinated)
                # 20% penalty per hallucinated citation (up to 60% max)
                penalty = min(0.60, hallucinated_count * 0.20)
                penalties['hallucinated_citations'] = penalty
                total_penalty += penalty
                logger.error(f"🚨 CRITICAL: {hallucinated_count} hallucinated citations detected! Penalty: {penalty:.0%}")
            
            # Also check citation coverage
            coverage = citation_result.get('citation_coverage', 1.0)
            if coverage < 0.5:
                penalty = 0.15  # 15% penalty for low citation coverage
                penalties['low_citation_coverage'] = penalty
                total_penalty += penalty
                logger.warning(f"⚠️ Low citation coverage ({coverage:.0%}), applying {penalty:.0%} penalty")
        
        # Penalty 2: Contradictions
        contradiction_result = agent_data.get('contradiction')
        if contradiction_result and contradiction_result.get('has_contradictions'):
            penalty = contradiction_result.get('confidence_penalty', 0.0)
            severity = contradiction_result.get('severity', 'unknown')
            penalties['contradictions'] = penalty
            total_penalty += penalty
            logger.warning(f"⚠️ Contradictions detected ({severity} severity), penalty: {penalty:.0%}")
        
        # Apply total penalty
        final_confidence = max(0.0, confidence - total_penalty)
        
        logger.info(f"Agent penalties: {total_penalty:.2%} | Confidence: {confidence:.2%} → {final_confidence:.2%}")
        
        return {
            'confidence': round(final_confidence, 3),
            'original_confidence': round(confidence, 3),
            'agent_penalties': penalties,
            'total_agent_penalty': round(total_penalty, 3),
            'label': self._get_confidence_label(final_confidence),
            'should_answer': self._should_answer(final_confidence),
            'message': self._get_confidence_message(self._get_confidence_label(final_confidence))
        }
    
    def _get_top_similarity(self, chunks: List[Dict]) -> float:
        """
        Get similarity score from top chunk
        """
        if not chunks:
            return 0.0
        
        # Try different score keys
        top_chunk = chunks[0]
        score = (
            top_chunk.get('score') or 
            top_chunk.get('similarity') or 
            top_chunk.get('boosted_score') or
            0.0
        )
        
        return float(score)
    
    def _calculate_consensus(self, chunks: List[Dict]) -> float:
        """
        Calculate consensus among top chunks
        
        High consensus = all chunks have similar scores
        Low consensus = scores vary widely
        """
        if len(chunks) < 2:
            return 1.0  # Single chunk = perfect consensus
        
        # Get top 3 scores
        scores = []
        for chunk in chunks[:3]:
            score = (
                chunk.get('score') or 
                chunk.get('similarity') or 
                chunk.get('boosted_score') or
                0.0
            )
            scores.append(float(score))
        
        if not scores or max(scores) == 0:
            return 0.0
        
        # Consensus = min / max (closer to 1 = high consensus)
        consensus = min(scores) / max(scores) if max(scores) > 0 else 0.0
        
        return consensus
    
    def _calculate_qa_similarity(self, query: str, answer: str) -> float:
        """
        Calculate semantic similarity between query and answer
        
        High similarity = answer addresses the query directly
        """
        try:
            # Get embeddings
            query_embedding = self.embedding_service.embed_text(query)
            answer_embedding = self.embedding_service.embed_text(answer[:500])  # First 500 chars
            
            # Cosine similarity
            similarity = self._cosine_similarity(query_embedding, answer_embedding)
            
            return max(0.0, min(1.0, similarity))
        except Exception as e:
            logger.warning(f"Error calculating Q-A similarity: {e}")
            return 0.5  # Default to neutral
    
    def _calculate_keyword_coverage(self, query: str, answer: str) -> float:
        """
        Calculate what percentage of query keywords appear in answer
        """
        # Extract keywords from query (remove stop words)
        stop_words = {
            'apa', 'yang', 'di', 'pada', 'untuk', 'dari', 'dengan', 
            'adalah', 'oleh', 'dalam', 'ke', 'dan', 'atau', 'itu',
            'ini', 'tersebut', 'apakah', 'bagaimana', 'kapan', 'dimana'
        }
        
        query_words = query.lower().split()
        keywords = [w for w in query_words if w not in stop_words and len(w) > 2]
        
        if not keywords:
            return 1.0  # No keywords to check
        
        # Check coverage in answer
        answer_lower = answer.lower()
        covered = sum(1 for kw in keywords if kw in answer_lower)
        
        coverage = covered / len(keywords)
        return coverage
    
    def _apply_penalties(self, answer: str, confidence: float, intent: Optional[str] = None) -> float:
        """
        Apply penalties for certain answer patterns
        Enhanced for SPBE with citation requirement
        
        Args:
            answer: Generated answer text
            confidence: Current confidence score
            intent: Question intent (e.g., 'definition') - if 'definition', skip citation penalty
        """
        answer_lower = answer.lower()
        penalty = 0.0
        
        # Penalty for "tidak menemukan" phrases
        not_found_phrases = [
            'tidak menemukan',
            'tidak ditemukan', 
            'tidak ada informasi',
            'tidak tersedia',
            'maaf'
        ]
        
        for phrase in not_found_phrases:
            if phrase in answer_lower:
                penalty += 0.5  # 50% penalty
                logger.info(f"Applied 'not found' penalty: {phrase}")
                break
        
        # Penalty for very short answers (<50 chars)
        if len(answer.strip()) < 50:
            penalty += 0.3  # 30% penalty
            logger.info("Applied short answer penalty")
        
        # CRITICAL FIX: Skip citation penalty for definition questions
        # Definition questions like "apa itu spbe?" don't need citations - they're asking for basic definitions
        is_definition_question = intent == 'definition'
        
        if not is_definition_question:
            # NEW: Strict penalty for lack of proper citations (anti-hallucination)
            # BUT: Only for non-definition questions
            citation_patterns = [
                r'(Pasal|pasal)\s+\d+',
                r'(Ayat|ayat)\s+\(\d+\)',
                r'(Perpres|perpres|PERPRES)\s+\d+',
                r'(PP|pp)\s+\d+',
                r'(Permen|permen|PERMEN)\s+\d+',
                r'(UU|uu)\s+\d+',
                r'(Nomor|nomor|NOMOR)\s+\d+'
            ]
            
            has_citation = any(re.search(pattern, answer) for pattern in citation_patterns)
            
            # Only apply citation penalty if answer is substantive (>100 chars) and factual
            is_factual = len(answer) > 100 and not any(phrase in answer_lower for phrase in not_found_phrases)
            
            if is_factual and not has_citation:
                penalty += 0.15  # REDUCED: 15% penalty (was 30%) for missing citations
                logger.warning("⚠️ Answer lacks proper citations (Pasal/Ayat/Nomor), applying 15% penalty")
            elif has_citation:
                # Bonus for proper citations (anti-penalty, actually)
                logger.info("✅ Answer has proper citations")
        else:
            logger.info("Skipping citation penalty for definition question")
        
        # Apply penalties (cap confidence at 0.0 minimum)
        final_confidence = max(0.0, confidence - penalty)
        
        if penalty > 0:
            logger.info(f"Total penalty applied: {penalty:.2f}, confidence: {confidence:.2f} -> {final_confidence:.2f}")
        
        return final_confidence
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        Calculate cosine similarity between two vectors
        """
        import numpy as np
        
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def _get_confidence_label(self, confidence: float) -> str:
        """
        Get human-readable confidence label
        """
        if confidence < self.VERY_LOW_THRESHOLD:
            return "very_low"
        elif confidence < self.LOW_THRESHOLD:
            return "low"
        elif confidence < self.MEDIUM_THRESHOLD:
            return "medium"
        else:
            return "high"
    
    def _should_answer(self, confidence: float) -> bool:
        """
        Decide whether to provide answer based on confidence
        """
        return confidence >= self.VERY_LOW_THRESHOLD
    
    def _get_confidence_message(self, label: str) -> str:
        """
        Get message to display based on confidence label
        """
        messages = {
            "very_low": "Maaf, saya tidak menemukan informasi yang cukup untuk menjawab pertanyaan ini dengan yakin.",
            "low": "Saya menemukan beberapa informasi terkait, namun confidence saya rendah. Harap verifikasi jawaban ini.",
            "medium": "Saya cukup yakin dengan jawaban ini berdasarkan dokumen yang tersedia.",
            "high": "Saya sangat yakin dengan jawaban ini berdasarkan dokumen yang tersedia."
        }
        return messages.get(label, "")


# Global instance
confidence_scorer = ConfidenceScorer()

