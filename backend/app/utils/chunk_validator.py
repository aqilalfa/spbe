"""
Chunk Quality Validation
Validasi kualitas chunk sebelum embedding
"""

import re
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def validate_chunk_quality(chunk: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate dan enrich chunk dengan quality metrics
    SPECIAL: Legal document aware - lebih lenient untuk struktur legal
    
    Args:
        chunk: Chunk dictionary dengan 'text' dan 'metadata'
        
    Returns:
        Chunk dengan quality score dan validation results
    """
    text = chunk.get('text', '').strip()
    metadata = chunk.get('metadata', {})
    
    # CRITICAL: Check if this is a legal document chunk
    is_legal_doc = metadata.get('is_legal_document', False)
    has_pasal = bool(metadata.get('pasal'))
    has_ayat = bool(metadata.get('ayat'))
    has_structure_metadata = has_pasal or has_ayat or bool(metadata.get('bab')) or bool(metadata.get('bagian'))
    
    issues = []
    quality_score = 1.0
    quality_metrics = {}
    quality_metrics["is_legal_document"] = is_legal_doc
    quality_metrics["has_legal_structure"] = has_structure_metadata
    
    # 1. Check minimum length - MORE LENIENT FOR LEGAL DOCS
    text_length = len(text)
    quality_metrics["length"] = text_length
    
    # Legal documents: Ayat bisa sangat pendek dan tetap valid
    # Contoh: "(1) Wajib." atau "(2) Dapat."
    if text_length == 0:
        issues.append("empty_chunk")
        quality_score = 0.0
    elif is_legal_doc or has_structure_metadata:
        # Legal document: lebih lenient
        if text_length < 20:  # Very short, even for legal
            issues.append("chunk_too_short")
            quality_score -= 0.2
        elif text_length < 40:  # Short, tapi mungkin valid untuk ayat pendek
            issues.append("chunk_short")
            quality_score -= 0.05  # Small penalty
    else:
        # Non-legal: lebih strict
        if text_length < 50:
            issues.append("chunk_too_short")
            quality_score -= 0.3
        elif text_length < 100:
            issues.append("chunk_short")
            quality_score -= 0.1
    
    # 2. Check if mostly whitespace/special chars
    if text_length > 0:
        whitespace_count = len([c for c in text if c.isspace()])
        whitespace_ratio = whitespace_count / text_length
        quality_metrics["whitespace_ratio"] = whitespace_ratio
        
        if whitespace_ratio > 0.5:  # More than 50% whitespace
            issues.append("too_many_whitespace")
            quality_score -= 0.3
    else:
        quality_metrics["whitespace_ratio"] = 1.0
    
    # 3. Check if header/footer (usually short, all caps, or special pattern)
    # SPECIAL: Legal documents often have all-caps headers that are VALID (BAB, Pasal, etc)
    is_header_footer = False
    if text_length < 100:
        # Legal document headers are VALID (Menimbang, Mengingat, MEMUTUSKAN, BAB, etc)
        legal_valid_headers = [
            r'^(menimbang|mengingat|memutuskan|menetapkan)\s*:',
            r'^bab\s+[ivxlcdm]+',
            r'^pasal\s+\d+',
            r'^bagian\s+',
            r'^undang-undang',
            r'^peraturan\s+(presiden|pemerintah|menteri)',
        ]
        
        is_legal_header = any(re.search(pattern, text, re.IGNORECASE) for pattern in legal_valid_headers)
        
        # All caps dan pendek = likely header, UNLESS it's a legal structure
        if text.isupper() and text_length < 80 and not (is_legal_doc or is_legal_header):
            is_header_footer = True
            issues.append("likely_header")
            quality_score -= 0.3
        
        # Pattern seperti "Halaman 1", "1 dari 10", etc
        if re.search(r'^(halaman|page|\d+\s+dari\s+\d+|\d+/\d+)$', text, re.IGNORECASE):
            is_header_footer = True
            issues.append("likely_page_number")
            quality_score -= 0.4
    
    quality_metrics["is_header_footer"] = is_header_footer
    
    # 4. Check informativeness (ada kata-kata bermakna untuk legal docs)
    meaningful_indicators = [
        'adalah', 'merupakan', 'wajib', 'harus', 'diwajibkan', 'dapat', 'mampu',
        'pasal', 'ayat', 'bab', 'bagian', 'nomor', 'tahun',
        'peraturan', 'undang', 'menteri', 'presiden', 'pemerintah',
        'sistem', 'instansi', 'lembaga', 'organisasi'
    ]
    
    text_lower = text.lower()
    found_indicators = [ind for ind in meaningful_indicators if ind in text_lower]
    quality_metrics["meaningful_indicators_count"] = len(found_indicators)
    
    if not found_indicators and text_length > 150:
        issues.append("low_informativeness")
        quality_score -= 0.2
    elif len(found_indicators) >= 3:
        # Bonus untuk chunks yang punya banyak indicators
        quality_score = min(1.0, quality_score + 0.1)
    
    # 5. Check for regulation structure markers (good sign)
    # Enhanced for legal document structures
    has_structure = bool(re.search(r'(pasal|ayat|bab|bagian|nomor)\s+(\d+)', text, re.IGNORECASE))
    
    # Also check for legal document markers
    legal_markers = [
        r'^(menimbang|mengingat|memutuskan|menetapkan)\s*:',
        r'\((\d+)\)\s+',  # Ayat format: (1), (2), etc
        r'[a-z]\)\s+',  # Sub-ayat: a), b), c)
        r'huruf\s+[a-z]',  # Legal numbering: huruf a, huruf b
    ]
    has_legal_format = any(re.search(pattern, text, re.IGNORECASE) for pattern in legal_markers)
    
    quality_metrics["has_structure_markers"] = has_structure
    quality_metrics["has_legal_format"] = has_legal_format
    
    # Bonus untuk struktur legal
    if has_structure or has_legal_format:
        bonus = 0.15 if (has_structure and has_legal_format) else 0.1
        quality_score = min(1.0, quality_score + bonus)
    
    # 6. Check for definition patterns (good sign for legal docs)
    has_definition = bool(re.search(r'(adalah|merupakan|didefinisikan|diartikan)', text, re.IGNORECASE))
    quality_metrics["has_definition"] = has_definition
    if has_definition:
        quality_score = min(1.0, quality_score + 0.05)  # Small bonus
    
    # 7. Check for obligation patterns (good sign)
    has_obligation = bool(re.search(r'(wajib|harus|diwajibkan|berkewajiban)', text, re.IGNORECASE))
    quality_metrics["has_obligation"] = has_obligation
    
    # 8. Check for duplicate/repeated content
    words = text.split()
    if len(words) > 10:
        unique_words = len(set(words))
        uniqueness_ratio = unique_words / len(words)
        quality_metrics["word_uniqueness"] = uniqueness_ratio
        
        if uniqueness_ratio < 0.5:  # Less than 50% unique words
            issues.append("high_repetition")
            quality_score -= 0.2
    
    # Final quality score
    quality_score = max(0.0, min(1.0, quality_score))
    
    # SPECIAL: Legal documents dengan struktur yang jelas, meskipun score rendah, tetap valid
    # Karena struktur legal (Pasal/Ayat) itu sendiri sudah memberikan context
    if is_legal_doc and has_structure_metadata:
        # Jika punya Pasal/Ayat/BAB, minimal threshold lebih rendah
        # Karena chunk ini sudah punya context yang jelas dari metadata
        if has_pasal or has_ayat:
            # Punya Pasal/Ayat = minimum threshold 0.5 untuk legal
            min_threshold = 0.5
        else:
            # Punya BAB/Bagian = minimum threshold 0.55
            min_threshold = 0.55
    else:
        # Non-legal: threshold normal 0.6
        min_threshold = 0.6
    
    # Update metadata
    metadata['quality_score'] = round(quality_score, 3)
    metadata['quality_issues'] = issues
    metadata['quality_metrics'] = quality_metrics
    metadata['is_valid'] = quality_score >= min_threshold
    metadata['quality_threshold'] = min_threshold  # Store threshold used
    
    chunk['metadata'] = metadata
    
    return chunk


def filter_valid_chunks(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Filter chunks berdasarkan quality validation
    
    Args:
        chunks: List of chunks
        
    Returns:
        List of valid chunks only
    """
    valid_chunks = []
    invalid_count = 0
    
    for chunk in chunks:
        validated_chunk = validate_chunk_quality(chunk)
        
        if validated_chunk['metadata'].get('is_valid', False):
            valid_chunks.append(validated_chunk)
        else:
            invalid_count += 1
            issues = validated_chunk['metadata'].get('quality_issues', [])
            score = validated_chunk['metadata'].get('quality_score', 0)
            logger.debug(f"Chunk filtered out (score: {score:.2f}): {issues}")
    
    if invalid_count > 0:
        logger.info(f"Filtered out {invalid_count}/{len(chunks)} invalid chunks (quality < 0.6)")
    
    return valid_chunks


def remove_duplicate_chunks(chunks: List[Dict[str, Any]], similarity_threshold: float = 0.95) -> List[Dict[str, Any]]:
    """
    Remove duplicate atau terlalu similar chunks
    
    Args:
        chunks: List of chunks
        similarity_threshold: Threshold untuk consider duplicate (0-1)
        
    Returns:
        List of unique chunks
    """
    unique_chunks = []
    seen_hashes = set()
    
    for chunk in chunks:
        text = chunk.get('text', '').strip()
        
        if not text:
            continue
        
        # Create hash dari text (first 200 chars untuk performance)
        text_preview = text[:200]
        text_hash = hash(text_preview)
        
        # Check exact duplicate
        if text_hash in seen_hashes:
            continue
        
        # Check similarity dengan chunks sebelumnya
        is_duplicate = False
        for prev_chunk in unique_chunks[-10:]:  # Check last 10 chunks
            prev_text = prev_chunk.get('text', '').strip()
            
            if not prev_text:
                continue
            
            # Check if one is substring of another
            if len(text) > 50 and len(prev_text) > 50:
                if text in prev_text or prev_text in text:
                    is_duplicate = True
                    break
                
                # Check word overlap
                words1 = set(text.lower().split())
                words2 = set(prev_text.lower().split())
                
                if words1 and words2:
                    intersection = len(words1 & words2)
                    union = len(words1 | words2)
                    similarity = intersection / union if union > 0 else 0
                    
                    if similarity >= similarity_threshold:
                        is_duplicate = True
                        break
        
        if not is_duplicate:
            seen_hashes.add(text_hash)
            unique_chunks.append(chunk)
    
    removed = len(chunks) - len(unique_chunks)
    if removed > 0:
        logger.info(f"Removed {removed} duplicate/similar chunks")
    
    return unique_chunks

