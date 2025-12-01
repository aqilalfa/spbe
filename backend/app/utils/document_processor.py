"""
Document Processing Utilities
Text extraction and chunking for various file formats
"""

import os
from typing import List, Dict, Any, Optional
import logging
from pathlib import Path

from app.utils.text_cleaner import clean_and_normalize_text, validate_text_quality

logger = logging.getLogger(__name__)


def chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50
) -> List[str]:
    """
    Split text into overlapping chunks
    
    Args:
        text: Input text
        chunk_size: Maximum characters per chunk
        chunk_overlap: Number of overlapping characters
        
    Returns:
        List of text chunks
    """
    if not text:
        return []
    
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        end = start + chunk_size
        
        # Try to break at sentence boundary
        if end < text_length:
            # Look for period, question mark, or exclamation within last 100 chars
            search_start = max(start, end - 100)
            last_period = text.rfind('.', search_start, end)
            last_question = text.rfind('?', search_start, end)
            last_exclamation = text.rfind('!', search_start, end)
            
            boundary = max(last_period, last_question, last_exclamation)
            if boundary > start:
                end = boundary + 1
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - chunk_overlap
    
    return chunks


def extract_text_from_txt(file_path: str) -> str:
    """Extract text from TXT file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read TXT file: {e}")
        raise RuntimeError(f"Failed to read TXT file: {e}")


def extract_text_from_md(file_path: str) -> str:
    """Extract text from Markdown file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Failed to read MD file: {e}")
        raise RuntimeError(f"Failed to read MD file: {e}")


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text from PDF file"""
    try:
        from pypdf import PdfReader
        
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        logger.error(f"Failed to read PDF file: {e}")
        raise RuntimeError(f"Failed to read PDF file: {e}")


def extract_text_from_docx(file_path: str) -> str:
    """Extract text from DOCX file"""
    try:
        from docx import Document
        
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        logger.error(f"Failed to read DOCX file: {e}")
        raise RuntimeError(f"Failed to read DOCX file: {e}")


def extract_text_from_file(file_path: str) -> str:
    """
    Extract text from file based on extension
    Includes text cleaning and quality validation
    
    Args:
        file_path: Path to file
        
    Returns:
        Extracted, cleaned, and validated text content
    """
    ext = Path(file_path).suffix.lower()
    
    extractors = {
        '.txt': extract_text_from_txt,
        '.md': extract_text_from_md,
        '.pdf': extract_text_from_pdf,
        '.docx': extract_text_from_docx,
        '.doc': extract_text_from_docx
    }
    
    extractor = extractors.get(ext)
    if not extractor:
        raise ValueError(f"Unsupported file type: {ext}")
    
    # Extract raw text
    raw_text = extractor(file_path)
    
    # Clean and normalize text
    cleaned_text = clean_and_normalize_text(raw_text)
    
    # Validate quality
    quality = validate_text_quality(cleaned_text)
    if not quality["is_valid"]:
        logger.warning(
            f"Text quality rendah (score: {quality['quality_score']:.2f}): {quality['issues']}. "
            f"File: {os.path.basename(file_path)}"
        )
    else:
        logger.debug(f"Text quality: {quality['quality_score']:.2f} - OK")
    
    return cleaned_text


def process_document(
    file_path: str,
    chunk_size: int = 512,
    chunk_overlap: int = 50,
    metadata: Optional[Dict[str, Any]] = None
) -> List[Dict[str, Any]]:
    """
    Process document: extract text and create chunks with metadata
    
    Args:
        file_path: Path to document file
        chunk_size: Maximum characters per chunk
        chunk_overlap: Overlapping characters between chunks
        metadata: Base metadata to include in all chunks
        
    Returns:
        List of chunks with text and metadata
    """
    # Extract text
    text = extract_text_from_file(file_path)
    
    # Create chunks
    text_chunks = chunk_text(text, chunk_size, chunk_overlap)
    
    # Prepare base metadata
    base_metadata = metadata or {}
    base_metadata.update({
        "filename": os.path.basename(file_path),
        "file_type": Path(file_path).suffix.lower(),
        "total_chunks": len(text_chunks)
    })
    
    # Create chunk documents
    documents = []
    for i, text_chunk in enumerate(text_chunks):
        chunk_metadata = base_metadata.copy()
        chunk_metadata.update({
            "chunk_index": i,
            "chunk_text_length": len(text_chunk)
        })
        
        documents.append({
            "text": text_chunk,
            "metadata": chunk_metadata
        })
    
    return documents
