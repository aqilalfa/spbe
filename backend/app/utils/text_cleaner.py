"""
Text Cleaning and Normalization Utilities
Untuk meningkatkan kualitas dataset sebelum embedding
"""

import re
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


def clean_and_normalize_text(text: str) -> str:
    """
    Clean and normalize text untuk meningkatkan kualitas dataset
    
    Steps:
    1. Fix encoding issues
    2. Normalize whitespace
    3. Remove special characters yang tidak berguna
    4. Normalize format Indonesia (angka, tanggal, dll)
    5. Fix common formatting issues
    
    Args:
        text: Raw text dari extraction
        
    Returns:
        Cleaned and normalized text
    """
    if not text:
        return ""
    
    try:
        # 1. Fix encoding issues
        # Ensure UTF-8 encoding, ignore invalid characters
        if isinstance(text, bytes):
            text = text.decode('utf-8', errors='ignore')
        else:
            text = text.encode('utf-8', errors='ignore').decode('utf-8')
        
        # 2. Remove zero-width characters (invisible chars)
        text = re.sub(r'[\u200b-\u200f\u202a-\u202e\ufeff]', '', text)
        
        # 3. Normalize whitespace (multiple spaces -> single space)
        text = re.sub(r'[ \t]+', ' ', text)
        
        # 4. Normalize line breaks (max 2 consecutive newlines)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # 5. Fix spacing around punctuation (Indonesian style)
        # "Pasal X ." -> "Pasal X."
        text = re.sub(r'\s+([.,;:!?])', r'\1', text)
        
        # 6. Normalize quotes (keep consistent)
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace("'", "'").replace("'", "'")
        
        # 7. Remove excessive punctuation (keep single, remove multiple)
        text = re.sub(r'[.]{4,}', '...', text)  # Multiple dots -> 3 dots
        text = re.sub(r'[-]{4,}', '---', text)  # Multiple dashes -> 3 dashes
        
        # 8. Fix common formatting issues
        # Remove leading/trailing spaces from each line
        lines = text.split('\n')
        lines = [line.strip() for line in lines]
        text = '\n'.join(lines)
        
        # 9. Normalize Indonesian number format
        # "Nomor 1 Tahun 2023" -> keep as is (already correct)
        # Fix spacing around numbers: "1 / 2023" -> "1/2023"
        text = re.sub(r'(\d+)\s*/\s*(\d+)', r'\1/\2', text)
        
        # 10. Final cleanup: trim whitespace
        text = text.strip()
        
        return text
        
    except Exception as e:
        logger.error(f"Error cleaning text: {e}")
        # Return original text if cleaning fails
        return text if isinstance(text, str) else ""


def validate_text_quality(text: str) -> Dict[str, Any]:
    """
    Validate text quality dan return metrics
    
    Args:
        text: Text to validate
        
    Returns:
        Dict dengan quality metrics
    """
    if not text:
        return {
            "is_valid": False,
            "quality_score": 0.0,
            "issues": ["empty_text"],
            "metrics": {}
        }
    
    issues = []
    quality_score = 1.0
    metrics = {}
    
    # Metric 1: Length check
    text_length = len(text)
    metrics["length"] = text_length
    
    if text_length < 50:
        issues.append("text_too_short")
        quality_score -= 0.3
    elif text_length < 100:
        issues.append("text_short")
        quality_score -= 0.1
    
    # Metric 2: Whitespace ratio
    if text_length > 0:
        whitespace_count = len([c for c in text if c.isspace()])
        whitespace_ratio = whitespace_count / text_length
        metrics["whitespace_ratio"] = whitespace_ratio
        
        if whitespace_ratio > 0.4:  # More than 40% whitespace
            issues.append("too_many_whitespace")
            quality_score -= 0.2
    else:
        metrics["whitespace_ratio"] = 1.0
    
    # Metric 3: Character diversity (avoid repeated chars)
    if text_length > 0:
        unique_chars = len(set(text)) / text_length
        metrics["char_diversity"] = unique_chars
        
        if unique_chars < 0.1:  # Less than 10% unique chars
            issues.append("low_character_diversity")
            quality_score -= 0.2
    else:
        metrics["char_diversity"] = 0.0
    
    # Metric 4: Check for meaningful words (Indonesian)
    meaningful_words = [
        'adalah', 'merupakan', 'wajib', 'harus', 'dapat', 'mampu',
        'pasal', 'ayat', 'bab', 'bagian', 'nomor', 'tahun',
        'peraturan', 'undang', 'menteri', 'presiden', 'pemerintah'
    ]
    text_lower = text.lower()
    found_words = sum(1 for word in meaningful_words if word in text_lower)
    metrics["meaningful_words"] = found_words
    
    if found_words == 0 and text_length > 100:
        issues.append("no_meaningful_words")
        quality_score -= 0.3
    
    # Metric 5: Check for common OCR artifacts
    if re.search(r'[^\w\s]{5,}', text):  # Too many special chars in a row
        issues.append("possible_ocr_artifacts")
        quality_score -= 0.1
    
    # Check for very long words (often OCR error)
    long_words = re.findall(r'\b\w{30,}\b', text)
    if long_words:
        metrics["long_words"] = len(long_words)
        issues.append("very_long_words")
        quality_score -= 0.1
    
    # Metric 6: Encoding check
    try:
        text.encode('utf-8')
        metrics["encoding_valid"] = True
    except UnicodeEncodeError:
        issues.append("encoding_issues")
        quality_score -= 0.2
        metrics["encoding_valid"] = False
    
    quality_score = max(0.0, min(1.0, quality_score))
    
    return {
        "is_valid": quality_score >= 0.6,
        "quality_score": quality_score,
        "issues": issues,
        "metrics": metrics
    }

