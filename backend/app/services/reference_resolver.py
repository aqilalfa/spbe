"""
Legal Document Reference Resolution System

Automatically resolves cross-references in legal documents:
- "sebagaimana dimaksud pada ayat (1)"
- "sebagaimana dimaksud dalam Pasal 5 ayat (4)"
- "sebagaimana dimaksud dalam huruf a"

This ensures complete context for accurate LLM responses.
"""

import re
from typing import List, Dict, Any, Optional, Set, Tuple
import logging
from motor.motor_asyncio import AsyncIOMotorClient

logger = logging.getLogger(__name__)


class ReferenceResolver:
    """
    Resolves cross-references in legal documents
    
    Features:
    1. Detect references (ayat, pasal, huruf, bagian)
    2. Fetch referenced content from ChromaDB
    3. Build complete context graph
    4. Prevent circular references
    """
    
    # Reference patterns
    REFERENCE_PATTERNS = {
        # "sebagaimana dimaksud pada ayat (1)"
        'ayat_same_pasal': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+ayat\s+\((\d+)\)',
            re.IGNORECASE
        ),
        
        # "sebagaimana dimaksud dalam Pasal 5 ayat (4)"
        'ayat_other_pasal': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+Pasal\s+(\d+[a-z]?)\s+ayat\s+\((\d+)\)',
            re.IGNORECASE
        ),
        
        # "sebagaimana dimaksud dalam Pasal 5"
        'pasal': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+Pasal\s+(\d+[a-z]?)',
            re.IGNORECASE
        ),
        
        # "sebagaimana dimaksud dalam huruf a"
        'huruf': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+huruf\s+([a-z])',
            re.IGNORECASE
        ),
        
        # "sebagaimana dimaksud dalam Bagian Kesatu"
        'bagian': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+Bagian\s+([\w\s]+)',
            re.IGNORECASE
        ),
        
        # "sebagaimana dimaksud dalam BAB II"
        'bab': re.compile(
            r'sebagaimana\s+dimaksud\s+(?:pada|dalam)\s+BAB\s+([IVXLCDM]+)',
            re.IGNORECASE
        ),
    }
    
    def __init__(self, vector_service, max_depth: int = 3):
        """
        Initialize reference resolver
        
        Args:
            vector_service: Vector service for querying ChromaDB
            max_depth: Maximum reference resolution depth (prevent infinite loops)
        """
        self.vector_service = vector_service
        self.max_depth = max_depth
    
    def detect_references(self, text: str, current_metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect all references in text
        
        Args:
            text: Chunk text
            current_metadata: Metadata of current chunk
            
        Returns:
            List of detected references with target metadata
        """
        references = []
        current_pasal = current_metadata.get('pasal', '')
        current_doc_type = current_metadata.get('document_type', '')
        current_doc_number = current_metadata.get('document_number', '')
        
        # 1. Ayat in same Pasal
        for match in self.REFERENCE_PATTERNS['ayat_same_pasal'].finditer(text):
            ayat_num = match.group(1)
            references.append({
                'type': 'ayat_same_pasal',
                'pasal': current_pasal,
                'ayat': f"({ayat_num})",
                'document_type': current_doc_type,
                'document_number': current_doc_number,
                'matched_text': match.group(0)
            })
        
        # 2. Ayat in other Pasal
        for match in self.REFERENCE_PATTERNS['ayat_other_pasal'].finditer(text):
            pasal_num = match.group(1)
            ayat_num = match.group(2)
            references.append({
                'type': 'ayat_other_pasal',
                'pasal': f"Pasal {pasal_num}",
                'ayat': f"({ayat_num})",
                'document_type': current_doc_type,
                'document_number': current_doc_number,
                'matched_text': match.group(0)
            })
        
        # 3. Whole Pasal reference
        for match in self.REFERENCE_PATTERNS['pasal'].finditer(text):
            # Skip if already matched by ayat_other_pasal
            if not self.REFERENCE_PATTERNS['ayat_other_pasal'].search(match.group(0)):
                pasal_num = match.group(1)
                references.append({
                    'type': 'pasal',
                    'pasal': f"Pasal {pasal_num}",
                    'document_type': current_doc_type,
                    'document_number': current_doc_number,
                    'matched_text': match.group(0)
                })
        
        # 4. Huruf reference (less common, but included)
        for match in self.REFERENCE_PATTERNS['huruf'].finditer(text):
            huruf = match.group(1)
            references.append({
                'type': 'huruf',
                'pasal': current_pasal,
                'huruf': huruf,
                'document_type': current_doc_type,
                'document_number': current_doc_number,
                'matched_text': match.group(0)
            })
        
        logger.info(f"Detected {len(references)} references in chunk")
        return references
    
    async def resolve_reference(
        self,
        reference: Dict[str, Any],
        collection_name: str,
        visited_refs: Set[str],
        source_filename: Optional[str] = None  # NEW: Source filename to prevent cross-contamination
    ) -> Optional[Dict[str, Any]]:
        """
        Resolve a single reference to actual content
        
        Args:
            reference: Reference metadata
            collection_name: ChromaDB collection name
            visited_refs: Set of already visited references (prevent loops)
            source_filename: Source filename to ensure same-document resolution (prevent cross-contamination)
            
        Returns:
            Resolved chunk with content or None if not found
        """
        # Create unique reference ID
        ref_id = f"{reference['document_number']}_{reference.get('pasal', '')}_{reference.get('ayat', '')}"
        
        # Check if already visited (prevent circular refs)
        if ref_id in visited_refs:
            logger.warning(f"Circular reference detected: {ref_id}")
            return None
        
        visited_refs.add(ref_id)
        
        # Build query filters
        filters = {}
        
        if reference.get('document_type'):
            filters['document_type'] = reference['document_type']
        if reference.get('document_number'):
            filters['document_number'] = reference['document_number']
        if reference.get('pasal'):
            filters['pasal'] = reference['pasal']
        if reference.get('ayat'):
            filters['ayat'] = reference['ayat']
        
        # CRITICAL FIX: Prevent cross-contamination by ensuring same-document resolution
        # Only resolve references within the same document (same filename)
        if source_filename:
            filters['filename'] = source_filename
            logger.debug(f"Restricting reference resolution to same document: {source_filename}")
        
        # Query ChromaDB
        try:
            results = await self.vector_service.query_with_filters(
                collection_name=collection_name,
                query_text="",  # No semantic search, just metadata filter
                filters=filters,
                n_results=1
            )
            
            if results and results.get('documents') and len(results['documents']) > 0:
                # Found referenced content
                chunk = {
                    'text': results['documents'][0],
                    'metadata': results['metadatas'][0] if results.get('metadatas') else {},
                    'distance': results['distances'][0] if results.get('distances') else 0.0,
                    'is_reference': True,
                    'reference_type': reference['type'],
                    'matched_text': reference['matched_text']
                }
                
                logger.info(f"[OK] Resolved reference: {reference['pasal']} {reference.get('ayat', '')}")
                return chunk
            else:
                logger.warning(f"[X] Reference not found: {reference['pasal']} {reference.get('ayat', '')}")
                return None
                
        except Exception as e:
            logger.error(f"Error resolving reference: {e}")
            return None
    
    async def resolve_all_references(
        self,
        chunks: List[Dict[str, Any]],
        collection_name: str,
        depth: int = 0,
        restrict_to_source_document: bool = True  # NEW: Prevent cross-contamination
    ) -> List[Dict[str, Any]]:
        """
        Recursively resolve all references in chunks
        
        Args:
            chunks: Initial chunks
            collection_name: ChromaDB collection
            depth: Current recursion depth
            restrict_to_source_document: If True, only resolve references within same document (prevent cross-contamination)
            
        Returns:
            Expanded chunks with all referenced content
        """
        if depth >= self.max_depth:
            logger.warning(f"Max reference depth ({self.max_depth}) reached")
            return chunks
        
        expanded_chunks = list(chunks)  # Copy original chunks
        visited_refs: Set[str] = set()
        new_chunks_found = False
        
        for chunk in chunks:
            # Skip if already a reference (prevent re-resolving)
            if chunk.get('metadata', {}).get('is_reference'):
                continue
            
            text = chunk.get('text', '')
            metadata = chunk.get('metadata', {})
            
            # CRITICAL: Get source filename to restrict reference resolution
            source_filename = None
            if restrict_to_source_document:
                source_filename = metadata.get('filename')
                if source_filename:
                    logger.debug(f"Restricting reference resolution for chunk to same document: {source_filename}")
            
            # Detect references
            references = self.detect_references(text, metadata)
            
            if not references:
                continue
            
            logger.info(f"Found {len(references)} references in chunk, resolving...")
            
            # Resolve each reference (with filename restriction to prevent cross-contamination)
            for ref in references:
                resolved_chunk = await self.resolve_reference(
                    ref, 
                    collection_name, 
                    visited_refs,
                    source_filename=source_filename  # Pass filename to restrict resolution
                )
                
                if resolved_chunk:
                    # Add to expanded chunks (insert right after current chunk for context flow)
                    expanded_chunks.append(resolved_chunk)
                    new_chunks_found = True
        
        # Recursively resolve references in newly added chunks
        if new_chunks_found and depth < self.max_depth - 1:
            # Only process newly added chunks
            new_chunks = [c for c in expanded_chunks if c.get('metadata', {}).get('is_reference')]
            if new_chunks:
                logger.info(f"Recursively resolving {len(new_chunks)} new chunks (depth {depth + 1})")
                additional_chunks = await self.resolve_all_references(
                    new_chunks,
                    collection_name,
                    depth + 1
                )
                # Add only truly new chunks (not duplicates)
                for ac in additional_chunks:
                    if ac not in expanded_chunks:
                        expanded_chunks.append(ac)
        
        logger.info(f"Reference resolution complete: {len(chunks)} -> {len(expanded_chunks)} chunks")
        return expanded_chunks
    
    def format_reference_context(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Format chunks with clear reference labels for LLM
        
        Args:
            chunks: All chunks (original + references)
            
        Returns:
            Formatted context string
        """
        formatted_parts = []
        
        for i, chunk in enumerate(chunks, 1):
            metadata = chunk.get('metadata', {})
            text = chunk.get('text', '')
            
            # Build header
            header_parts = []
            
            if metadata.get('is_reference'):
                header_parts.append("[REF]")  # Use ASCII instead of emoji for logging compatibility
                if metadata.get('matched_text'):
                    header_parts.append(f"dari: '{metadata['matched_text']}'")
            else:
                header_parts.append("[MAIN]")  # Use ASCII instead of emoji
            
            # Add location
            location = []
            if metadata.get('document_type'):
                location.append(metadata['document_type'])
            if metadata.get('document_number'):
                location.append(metadata['document_number'])
            if metadata.get('pasal'):
                location.append(metadata['pasal'])
            if metadata.get('ayat'):
                location.append(f"Ayat {metadata['ayat']}")
            
            if location:
                header_parts.append(' - '.join(location))
            
            # Format chunk
            header = ' | '.join(header_parts)
            formatted_parts.append(f"[{i}] {header}\n{text}\n")
        
        return "\n---\n".join(formatted_parts)


# Utility function for easy integration
async def enhance_chunks_with_references(
    chunks: List[Dict[str, Any]],
    vector_service,
    collection_name: str,
    max_depth: int = 2,
    restrict_to_source_document: bool = True  # NEW: Prevent cross-contamination by default
) -> Tuple[List[Dict[str, Any]], str]:
    """
    Convenience function to enhance chunks with referenced content
    
    Args:
        chunks: Original retrieved chunks
        vector_service: Vector service instance
        collection_name: ChromaDB collection
        max_depth: Max reference resolution depth
        restrict_to_source_document: If True, only resolve references within same document (prevent cross-contamination)
        
    Returns:
        (expanded_chunks, formatted_context)
    """
    resolver = ReferenceResolver(vector_service, max_depth)
    
    # Resolve references (with cross-contamination prevention)
    expanded_chunks = await resolver.resolve_all_references(
        chunks,
        collection_name,
        depth=0,
        restrict_to_source_document=restrict_to_source_document
    )
    
    # Format for LLM
    formatted_context = resolver.format_reference_context(expanded_chunks)
    
    return expanded_chunks, formatted_context
