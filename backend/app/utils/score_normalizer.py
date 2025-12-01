"""
Score Normalization Utility
Handles normalization, validation, and conversion of similarity/relevance scores
"""

import math
import logging
from typing import Optional, List

logger = logging.getLogger(__name__)


def validate_score(score: Optional[float]) -> float:
    """
    Validate and sanitize score input
    
    Args:
        score: Raw score value (can be None, NaN, Infinity, negative, etc.)
        
    Returns:
        Validated score in [0.0, 1.0] range, or 0.0 for invalid inputs
        
    Examples:
        validate_score(0.85) -> 0.85
        validate_score(-0.5) -> 0.0 (clamped)
        validate_score(1.5) -> 1.0 (clamped)
        validate_score(None) -> 0.0
        validate_score(float('nan')) -> 0.0
    """
    if score is None:
        logger.debug("Score is None, returning 0.0")
        return 0.0
    
    # Check for NaN
    if isinstance(score, float) and math.isnan(score):
        logger.warning("Score is NaN, returning 0.0")
        return 0.0
    
    # Check for Infinity
    if isinstance(score, float) and math.isinf(score):
        logger.warning(f"Score is Infinity ({score}), clamping to bounds")
        return 1.0 if score > 0 else 0.0
    
    try:
        score_float = float(score)
    except (ValueError, TypeError):
        logger.warning(f"Cannot convert score to float: {score}, returning 0.0")
        return 0.0
    
    # Clamp to [0.0, 1.0] range
    validated = max(0.0, min(1.0, score_float))
    
    if validated != score_float:
        logger.debug(f"Score clamped: {score_float} -> {validated}")
    
    return validated


def normalize_score(
    score: float,
    min_val: float = 0.0,
    max_val: float = 1.0,
    target_min: float = 0.0,
    target_max: float = 1.0
) -> float:
    """
    Normalize score from [min_val, max_val] range to [target_min, target_max] range
    
    Uses Min-Max normalization: (score - min) / (max - min) * (target_max - target_min) + target_min
    
    Args:
        score: Score to normalize
        min_val: Minimum value in source range
        max_val: Maximum value in source range
        target_min: Minimum value in target range (default: 0.0)
        target_max: Maximum value in target range (default: 1.0)
        
    Returns:
        Normalized score in [target_min, target_max] range
        
    Examples:
        normalize_score(0.5, min_val=0.0, max_val=1.0) -> 0.5
        normalize_score(0.5, min_val=-1.0, max_val=1.0) -> 0.75
        normalize_score(0.003, min_val=0.001, max_val=0.1) -> ~0.02
    """
    score = validate_score(score)
    
    # Validate range parameters
    if max_val <= min_val:
        logger.warning(f"Invalid range: max_val ({max_val}) <= min_val ({min_val}), returning target_min")
        return target_min
    
    if target_max <= target_min:
        logger.warning(f"Invalid target range: target_max ({target_max}) <= target_min ({target_min})")
        return target_min
    
    # Clamp score to source range first
    score_clamped = max(min_val, min(max_val, score))
    
    # Handle edge case: all scores are the same
    if max_val == min_val:
        return (target_min + target_max) / 2.0
    
    # Min-Max normalization
    normalized = ((score_clamped - min_val) / (max_val - min_val)) * (target_max - target_min) + target_min
    
    # Clamp to target range (safety check)
    normalized = max(target_min, min(target_max, normalized))
    
    return float(normalized)


def score_to_percentage(score: Optional[float]) -> float:
    """
    Convert score (0.0-1.0) to percentage (0-100) with validation
    
    Args:
        score: Score value in [0.0, 1.0] range
        
    Returns:
        Percentage value in [0.0, 100.0] range
        
    Examples:
        score_to_percentage(0.85) -> 85.0
        score_to_percentage(-0.5) -> 0.0 (clamped)
        score_to_percentage(1.5) -> 100.0 (clamped)
        score_to_percentage(None) -> 0.0
    """
    validated_score = validate_score(score)
    percentage = validated_score * 100.0
    
    # Double-check bounds (should always be 0-100 after validation)
    percentage = max(0.0, min(100.0, percentage))
    
    return round(percentage, 2)


def normalize_rrf_score(rrf_score: float, all_scores: List[float]) -> float:
    """
    Normalize RRF (Reciprocal Rank Fusion) scores to [0.0, 1.0] range
    
    RRF scores are typically very small (0.001-0.1), so we use Min-Max normalization
    to spread them across full 0-1 range for better interpretability.
    
    Args:
        rrf_score: Single RRF score to normalize
        all_scores: All RRF scores in the batch (for min/max calculation)
        
    Returns:
        Normalized score in [0.0, 1.0] range
    """
    if not all_scores:
        logger.warning("Empty all_scores list, returning 0.0")
        return 0.0
    
    # Validate all scores
    validated_scores = [validate_score(s) for s in all_scores]
    
    min_score = min(validated_scores)
    max_score = max(validated_scores)
    
    # If all scores are the same, return neutral value
    if max_score == min_score:
        return 0.5
    
    # Min-Max normalize
    normalized = normalize_score(
        score=rrf_score,
        min_val=min_score,
        max_val=max_score,
        target_min=0.0,
        target_max=1.0
    )
    
    return normalized


def get_score_from_chunk(chunk: dict, prioritize_reranker: bool = True) -> float:
    """
    Extract and validate score from chunk with proper priority order
    
    Priority order (if prioritize_reranker=True):
    1. reranker_score (if available and valid)
    2. score
    3. similarity
    4. rrf_score
    5. default: 0.0
    
    Args:
        chunk: Chunk dictionary with potential score fields
        prioritize_reranker: Whether to prioritize reranker_score
        
    Returns:
        Validated score in [0.0, 1.0] range
    """
    score = None
    
    if prioritize_reranker:
        # Try reranker_score first (most accurate after reranking)
        score = chunk.get('reranker_score')
        if score is not None:
            return validate_score(score)
    
    # Try 'score' field
    score = chunk.get('score')
    if score is not None:
        return validate_score(score)
    
    # Try 'similarity' field
    score = chunk.get('similarity')
    if score is not None:
        return validate_score(score)
    
    # Try 'rrf_score' (from hybrid search)
    score = chunk.get('rrf_score')
    if score is not None:
        return validate_score(score)
    
    # Try 'reranker_score' if not already tried
    if not prioritize_reranker:
        score = chunk.get('reranker_score')
        if score is not None:
            return validate_score(score)
    
    # Default to 0.0
    logger.debug(f"No valid score found in chunk, using 0.0. Available keys: {list(chunk.keys())}")
    return 0.0

