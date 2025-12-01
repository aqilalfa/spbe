"""
Answer Validator Service
Validates RAG answers for completeness, accuracy, and multi-document synthesis
"""

import re
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class AnswerValidator:
    """
    Validate RAG answers for quality and completeness
    """
    
    def __init__(self):
        # Document reference patterns
        self.doc_patterns = [
            # Full format: "Peraturan BRIN No 1 Tahun 2024"
            r'(Peraturan|Permen|Perpres|PP|UU|SE|Perda|Kepmen)\s+\w+\s+(?:No\.?|Nomor)\s*\d+(?:/\d+)?\s+Tahun\s+\d{4}',
            # Short format: "Permen Kominfo 16/2022"
            r'(Permen|Perpres|PP|UU)\s+\w+\s+\d+/\d{4}',
            # Abbreviated: "Perpres 95/2018"
            r'(Perpres|Permen|PP|UU|SE)\s+\d+/\d{4}',
        ]
        
        # Authority vs Executor keywords
        self.authority_keywords = [
            'kewenangan', 'berwenang', 'memiliki.*?wewenang', 'otoritas',
            'bertanggung jawab', 'tanggung jawab'
        ]
        
        self.executor_keywords = [
            'melaksanakan', 'menunjuk', 'pelaksana', 'ditunjuk',
            'dilaksanakan oleh', 'dijalankan oleh', 'executor'
        ]
        
        self.fallback_keywords = [
            'fallback', 'alternatif', 'jika.*?belum', 'opsi lain',
            'dapat.*?sebagai pengganti'
        ]
    
    def validate_multi_document_answer(
        self,
        query: str,
        answer: str,
        sources: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Validate if answer properly synthesizes all mentioned documents
        
        Args:
            query: Original user query
            answer: Generated answer from RAG
            sources: List of source documents used
            
        Returns:
            Validation result with completeness score and issues
        """
        logger.info("=" * 60)
        logger.info("VALIDATING MULTI-DOCUMENT ANSWER")
        logger.info("=" * 60)
        
        # Extract document references from query
        mentioned_docs = self._extract_doc_refs(query)
        logger.info(f"Documents mentioned in query: {mentioned_docs}")
        
        # Extract document references from answer
        used_docs = self._extract_doc_refs(answer)
        logger.info(f"Documents referenced in answer: {used_docs}")
        
        # Check if answer uses all mentioned documents
        missing_docs = []
        for doc in mentioned_docs:
            # Normalize and check if doc is used in answer
            if not any(self._normalize_doc_ref(doc) in self._normalize_doc_ref(used) 
                      for used in used_docs):
                missing_docs.append(doc)
        
        logger.info(f"Missing documents in answer: {missing_docs}")
        
        # Check for authority vs executor distinction
        has_authority = self._has_keywords(answer, self.authority_keywords)
        has_executor = self._has_keywords(answer, self.executor_keywords)
        has_fallback = self._has_keywords(answer, self.fallback_keywords)
        
        logger.info(f"Authority keywords found: {has_authority}")
        logger.info(f"Executor keywords found: {has_executor}")
        logger.info(f"Fallback keywords found: {has_fallback}")
        
        # Check for hierarchy explanation
        has_hierarchy = self._has_hierarchy_structure(answer)
        logger.info(f"Hierarchy structure found: {has_hierarchy}")
        
        # Calculate completeness score
        completeness = 1.0
        issues = []
        
        # Penalty for missing documents (30% per document)
        if missing_docs:
            penalty = min(0.6, 0.3 * len(missing_docs))  # Max 60% penalty
            completeness -= penalty
            issues.append({
                'type': 'missing_documents',
                'severity': 'high',
                'message': f"Answer tidak menggunakan dokumen: {', '.join(missing_docs)}",
                'penalty': penalty
            })
        
        # Penalty for not distinguishing authority vs executor (30%)
        if len(mentioned_docs) > 0 and not (has_authority and has_executor):
            completeness -= 0.3
            issues.append({
                'type': 'no_authority_distinction',
                'severity': 'high',
                'message': "Answer tidak membedakan 'yang berwenang' vs 'yang melaksanakan'",
                'penalty': 0.3
            })
        
        # Penalty for missing hierarchy (20%)
        if len(mentioned_docs) > 1 and not has_hierarchy:
            completeness -= 0.2
            issues.append({
                'type': 'no_hierarchy',
                'severity': 'medium',
                'message': "Answer tidak menjelaskan hierarki/hubungan antar dokumen",
                'penalty': 0.2
            })
        
        # Bonus for fallback information (+10%)
        if has_fallback:
            completeness = min(1.0, completeness + 0.1)
            logger.info("Bonus +10% for including fallback information")
        
        completeness = max(0.0, completeness)
        
        is_valid = completeness >= 0.7
        
        result = {
            'is_valid': is_valid,
            'completeness_score': completeness,
            'mentioned_documents': mentioned_docs,
            'used_documents': used_docs,
            'missing_documents': missing_docs,
            'has_authority_distinction': has_authority and has_executor,
            'has_hierarchy': has_hierarchy,
            'has_fallback': has_fallback,
            'issues': issues,
            'requires_requery': not is_valid and len(mentioned_docs) > 1
        }
        
        logger.info(f"Validation result: {'VALID' if is_valid else 'INVALID'} (score: {completeness:.2f})")
        
        return result
    
    def _extract_doc_refs(self, text: str) -> List[str]:
        """Extract all document references from text"""
        refs = []
        
        for pattern in self.doc_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            refs.extend(matches)
        
        # Also look for specific mentions like "BRIN" or "Kominfo"
        if 'BRIN' in text.upper():
            specific_matches = re.findall(
                r'(?:Peraturan\s+)?BRIN\s+(?:No\.?|Nomor)?\s*\d+(?:/\d+)?\s+(?:Tahun\s+)?\d{4}',
                text,
                re.IGNORECASE
            )
            refs.extend(specific_matches)
        
        if 'KOMINFO' in text.upper():
            specific_matches = re.findall(
                r'(?:Permen\s+)?Kominfo\s+(?:No\.?|Nomor)?\s*\d+(?:/\d+)?\s+(?:Tahun\s+)?\d{4}',
                text,
                re.IGNORECASE
            )
            refs.extend(specific_matches)
        
        # Deduplicate
        unique_refs = []
        seen_normalized = set()
        
        for ref in refs:
            if isinstance(ref, tuple):
                ref = ' '.join(ref)
            
            normalized = self._normalize_doc_ref(ref)
            if normalized and normalized not in seen_normalized:
                unique_refs.append(ref)
                seen_normalized.add(normalized)
        
        return unique_refs
    
    def _normalize_doc_ref(self, ref: str) -> str:
        """Normalize document reference for comparison"""
        if isinstance(ref, tuple):
            ref = ' '.join(ref)
        
        # Remove extra spaces and normalize
        ref = re.sub(r'\s+', ' ', ref.strip()).lower()
        
        # Normalize "No 1" vs "Nomor 1" vs "1"
        ref = re.sub(r'(?:no\.?|nomor)\s*', '', ref)
        
        # Normalize "Tahun" optional
        ref = re.sub(r'\s*tahun\s*', '/', ref)
        
        return ref
    
    def _has_keywords(self, text: str, keywords: List[str]) -> bool:
        """Check if text contains any of the keywords"""
        text_lower = text.lower()
        
        for keyword in keywords:
            if re.search(keyword, text_lower):
                return True
        
        return False
    
    def _has_hierarchy_structure(self, text: str) -> bool:
        """Check if answer has hierarchy/structure explanation"""
        hierarchy_patterns = [
            r'dengan demikian:',
            r'kesimpulan.*?:',
            r'pemegang kewenangan.*?pelaksana',
            r'kewenangan.*?pelaksanaan',
            r'-.*?:.*?\n.*?-.*?:',  # Bullet points with structure
            r'pertama.*?kedua',
            r'hierarki',
            r'struktur.*?kewenangan'
        ]
        
        text_lower = text.lower()
        
        for pattern in hierarchy_patterns:
            if re.search(pattern, text_lower):
                return True
        
        return False
    
    def generate_enhanced_query(
        self,
        original_query: str,
        validation_result: Dict[str, Any]
    ) -> str:
        """
        Generate an enhanced query based on validation issues
        
        Args:
            original_query: Original user query
            validation_result: Validation result from validate_multi_document_answer
            
        Returns:
            Enhanced query with explicit instructions
        """
        if validation_result['is_valid']:
            return original_query
        
        enhancements = []
        
        # Add explicit document requirement
        if validation_result['missing_documents']:
            missing = ', '.join(validation_result['missing_documents'])
            enhancements.append(
                f"WAJIB gunakan informasi dari SEMUA dokumen berikut: {missing}"
            )
        
        # Add authority vs executor instruction
        if not validation_result['has_authority_distinction']:
            enhancements.append(
                "Jelaskan dengan JELAS: (1) Siapa yang MEMILIKI KEWENANGAN, dan (2) Siapa yang MELAKSANAKAN"
            )
        
        # Add hierarchy instruction
        if not validation_result['has_hierarchy']:
            enhancements.append(
                "Jelaskan HIERARKI: Pihak berwenang → Pihak pelaksana → Alternatif (jika ada)"
            )
        
        if enhancements:
            enhanced_query = f"{original_query}\n\nINSTRUKSI TAMBAHAN:\n" + "\n".join(f"- {e}" for e in enhancements)
            logger.info(f"Generated enhanced query with {len(enhancements)} additional instructions")
            return enhanced_query
        
        return original_query
    
    def assess_answer_quality(self, answer: str, query: str) -> Dict[str, Any]:
        """
        Quick quality assessment for any answer
        
        Args:
            answer: Generated answer
            query: Original query
            
        Returns:
            Quality assessment dict
        """
        # Check for explicit "not found" statements
        not_found_patterns = [
            'tidak ditemukan',
            'tidak tersedia',
            'tidak ada',
            'informasi.*?tidak.*?dalam'
        ]
        
        has_not_found = any(re.search(p, answer.lower()) for p in not_found_patterns)
        
        # Check for citations
        citation_patterns = [
            r'(Pasal|pasal)\s+\d+',
            r'(Ayat|ayat)\s+\(\d+\)',
            r'(Perpres|PP|Permen|UU|SE)\s+\d+',
        ]
        
        citation_count = sum(len(re.findall(p, answer)) for p in citation_patterns)
        
        # Check answer length
        word_count = len(answer.split())
        
        # Check for multiple sources
        source_count = len(self._extract_doc_refs(answer))
        
        quality_score = 1.0
        
        # Penalties
        if word_count < 50 and not has_not_found:
            quality_score -= 0.2  # Too short
        
        if citation_count == 0 and word_count > 100:
            quality_score -= 0.3  # No citations for long answer
        
        # Bonuses
        if citation_count > 3:
            quality_score = min(1.0, quality_score + 0.1)  # Multiple citations
        
        if source_count > 1:
            quality_score = min(1.0, quality_score + 0.1)  # Multiple sources
        
        quality_score = max(0.0, quality_score)
        
        return {
            'quality_score': quality_score,
            'word_count': word_count,
            'citation_count': citation_count,
            'source_count': source_count,
            'has_explicit_not_found': has_not_found,
            'is_acceptable': quality_score >= 0.6
        }


# Global instance
answer_validator = AnswerValidator()






