"""
Context Enhancement Service
Enriches context with additional information for better LLM understanding
"""

import re
from typing import Dict, Any, List, Optional, Tuple
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ContextEnhancer:
    """
    Enhance context with:
    1. Document relationships (related Pasal, amendments)
    2. Temporal context (effective dates, periods)
    3. Entity extraction (organizations, people, places)
    4. Definitional context (glossary terms)
    5. Hierarchical context (BAB > Bagian > Pasal structure)
    """
    
    # SPBE-focused entities
    ENTITIES = {
        'organizations': [
            # Ministries & Government Bodies
            'Kementerian Komunikasi dan Informatika', 'KOMINFO',
            'Kementerian Pendayagunaan Aparatur Negara', 'MENPANRB', 'KEMENPAN RB',
            'Kementerian Dalam Negeri', 'KEMENDAGRI',
            'BSSN', 'Badan Siber dan Sandi Negara',
            'BPKP', 'Badan Pengawasan Keuangan dan Pembangunan',
            'LKPP', 'Lembaga Kebijakan Pengadaan',
            'PPN', 'Bappena', 'BAPPENA', 'Perencanaan Pembangunan Nasional',
            'Badan Perencanaan Pembangunan Nasional', 'Kepala Badan Perencanaan Pembangunan Nasional',
            
            # Government Levels
            'Instansi Pusat', 'Instansi Daerah',
            'Pemerintah Provinsi', 'Pemerintah Kabupaten', 'Pemerintah Kota',
            'Pemerintah Desa',
            
            # Organizational Units
            'Kementerian', 'Lembaga', 'Direktorat', 'Balai', 'Pusat',
            'Dinas', 'Badan', 'Kantor'
        ],
        'spbe_concepts': [
            # Core SPBE
            'SPBE', 'Sistem Pemerintahan Berbasis Elektronik',
            'Arsitektur SPBE', 'Domain SPBE', 'Peta Rencana SPBE',
            
            # Technical Concepts
            'Interoperabilitas', 'Integrasi', 'Layanan SPBE',
            'Layanan Publik', 'Aplikasi SPBE', 'Sistem Informasi',
            'Infrastruktur TIK', 'Data Center', 'Cloud Computing',
            
            # Governance & Security
            'Keamanan Informasi', 'Audit TIK', 'Tata Kelola SPBE',
            'Manajemen Keamanan', 'Proteksi Data', 'Sertifikasi Elektronik',
            'Tanda Tangan Elektronik',
            
            # Process & Implementation
            'Pengembangan SPBE', 'Implementasi SPBE', 'Evaluasi SPBE',
            'Penilaian SPBE', 'Monitoring SPBE'
        ],
        'positions': [
            'Menteri', 'Kepala', 'Direktur Jenderal', 'Dirjen',
            'Direktur', 'Kepala Dinas', 'Pimpinan',
            'Pegawai', 'ASN', 'PNS', 'PPPK',
            'Pengelola TIK', 'Koordinator SPBE', 'Tim SPBE'
        ],
        'document_types': [
            # All Levels
            'UNDANG-UNDANG', 'UU',
            'PERATURAN PRESIDEN', 'PERPRES',
            'PERATURAN PEMERINTAH', 'PP',
            'PERATURAN MENTERI', 'PERMEN',
            'KEPUTUSAN MENTERI', 'KEPMEN',
            'SURAT EDARAN', 'SE',
            'PERATURAN DAERAH', 'PERDA',
            
            # Specific
            'PERMENPAN RB', 'PERMEN KOMINFO',
            'PERKA BSSN', 'PERATURAN BSSN',
            
            # Administrative
            'Keputusan', 'Instruksi', 'Pedoman', 'Panduan', 'Standar'
        ]
    }
    
    def __init__(self):
        """Initialize context enhancer"""
        pass
    
    def enhance_chunks(
        self,
        chunks: List[Dict[str, Any]],
        question: str = "",
        intent_info: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Enhance chunks with additional context
        
        Args:
            chunks: Retrieved chunks
            question: User question (for context)
            intent_info: Question intent classification
            
        Returns:
            Enhanced chunks with additional metadata
        """
        enhanced_chunks = []
        
        for chunk in chunks:
            # Add entity information
            chunk = self._add_entity_info(chunk)
            
            # Add temporal context
            chunk = self._add_temporal_context(chunk)
            
            # Add definitional context
            chunk = self._add_definitional_context(chunk)
            
            # Add hierarchical context
            chunk = self._add_hierarchical_context(chunk)
            
            # Add relevance explanation
            if question:
                chunk = self._add_relevance_explanation(chunk, question, intent_info)
            
            enhanced_chunks.append(chunk)
        
        return enhanced_chunks
    
    def _add_entity_info(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and add entity information"""
        text = chunk.get('text', '')
        metadata = chunk.get('metadata', {})
        
        # CRITICAL FIX: Initialize all entity types from ENTITIES
        entities_found = {
            entity_type: [] for entity_type in self.ENTITIES.keys()
        }
        
        # Extract entities
        for entity_type, entity_list in self.ENTITIES.items():
            for entity in entity_list:
                if entity.lower() in text.lower():
                    entities_found[entity_type].append(entity)
        
        # Remove duplicates
        for key in entities_found:
            entities_found[key] = list(set(entities_found[key]))
        
        if any(entities_found.values()):
            metadata['entities'] = entities_found
            chunk['metadata'] = metadata
        
        return chunk
    
    def _add_temporal_context(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """Extract temporal information"""
        text = chunk.get('text', '')
        metadata = chunk.get('metadata', {})
        
        temporal_info = {}
        
        # Extract days of week
        days_pattern = r'\b(senin|selasa|rabu|kamis|jumat|sabtu|minggu)\b'
        days = re.findall(days_pattern, text.lower())
        if days:
            temporal_info['days_of_week'] = list(set(days))
        
        # Extract time periods
        periods_pattern = r'\b(pagi|siang|sore|malam)\b'
        periods = re.findall(periods_pattern, text.lower())
        if periods:
            temporal_info['time_periods'] = list(set(periods))
        
        # Extract durations
        duration_patterns = [
            r'(\d+)\s*(hari|minggu|bulan|tahun)',
            r'selama\s+(\d+)\s*(hari|minggu|bulan|tahun)',
            r'dalam waktu\s+(\d+)\s*(hari|minggu|bulan|tahun)'
        ]
        
        durations = []
        for pattern in duration_patterns:
            matches = re.findall(pattern, text.lower())
            durations.extend([f"{num} {unit}" for num, unit in matches])
        
        if durations:
            temporal_info['durations'] = durations
        
        # Extract dates
        date_patterns = [
            r'\b(\d{1,2})\s+(januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|november|desember)\s+(\d{4})\b',
            r'\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b'
        ]
        
        dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, text.lower(), re.IGNORECASE)
            if matches:
                dates.extend([' '.join(match) if isinstance(match, tuple) else match for match in matches])
        
        if dates:
            temporal_info['dates'] = dates
        
        if temporal_info:
            metadata['temporal_context'] = temporal_info
            chunk['metadata'] = metadata
        
        return chunk
    
    def _add_definitional_context(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """Identify if chunk contains definitions"""
        text = chunk.get('text', '')
        metadata = chunk.get('metadata', {})
        
        # Patterns for definitions
        definition_patterns = [
            r'(.+?)\s+adalah\s+(.+?)(?:\.|$)',
            r'(.+?)\s+merupakan\s+(.+?)(?:\.|$)',
            r'yang dimaksud dengan\s+(.+?)\s+adalah\s+(.+?)(?:\.|$)',
            r'pengertian\s+(.+?)\s+adalah\s+(.+?)(?:\.|$)'
        ]
        
        definitions = []
        for pattern in definition_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if len(match) == 2:
                    term, definition = match
                    # Clean up
                    term = term.strip()[:100]  # Max 100 chars
                    definition = definition.strip()[:300]  # Max 300 chars
                    if len(term) > 3 and len(definition) > 10:
                        definitions.append({
                            'term': term,
                            'definition': definition
                        })
        
        if definitions:
            metadata['contains_definitions'] = True
            metadata['definitions'] = definitions[:5]  # Max 5 definitions
            chunk['metadata'] = metadata
        
        return chunk
    
    def _add_hierarchical_context(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """Add hierarchical structure information"""
        metadata = chunk.get('metadata', {})
        
        # Build hierarchical path
        hierarchy = []
        
        if metadata.get('bab'):
            hierarchy.append(metadata['bab'])
        if metadata.get('bagian'):
            hierarchy.append(metadata['bagian'])
        if metadata.get('pasal'):
            hierarchy.append(metadata['pasal'])
        if metadata.get('ayat'):
            hierarchy.append(f"Ayat {metadata['ayat']}")
        
        if hierarchy:
            metadata['hierarchy_path'] = ' > '.join(hierarchy)
            metadata['hierarchy_level'] = len(hierarchy)
            chunk['metadata'] = metadata
        
        return chunk
    
    def _add_relevance_explanation(
        self,
        chunk: Dict[str, Any],
        question: str,
        intent_info: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Add explanation of why this chunk is relevant
        
        This helps LLM understand relevance
        """
        text = chunk.get('text', '').lower()
        question_lower = question.lower()
        metadata = chunk.get('metadata', {})
        
        relevance_signals = []
        
        # Check for keyword matches
        question_words = set(question_lower.split())
        text_words = set(text.split())
        common_words = question_words & text_words
        
        # Filter out stop words
        stop_words = {'apa', 'yang', 'di', 'pada', 'untuk', 'dari', 'dengan', 
                     'adalah', 'dan', 'atau', 'ke', 'dalam'}
        meaningful_matches = [w for w in common_words if w not in stop_words and len(w) > 2]
        
        if meaningful_matches:
            relevance_signals.append(f"Mengandung kata kunci: {', '.join(meaningful_matches[:5])}")
        
        # Check for specific references
        if intent_info and intent_info.get('has_specific_reference'):
            if metadata.get('pasal') or metadata.get('ayat'):
                relevance_signals.append(f"Pasal/Ayat yang diminta: {metadata.get('hierarchy_path', '')}")
        
        # Check for definitions
        if metadata.get('contains_definitions'):
            relevance_signals.append("Mengandung definisi penting")
        
        # Check for entities
        if metadata.get('entities'):
            entities = metadata['entities']
            all_entities = []
            for entity_type, entity_list in entities.items():
                all_entities.extend(entity_list)
            if all_entities:
                relevance_signals.append(f"Menyebut entitas: {', '.join(all_entities[:3])}")
        
        # Check for temporal match
        if intent_info and intent_info.get('temporal_context'):
            temporal = intent_info['temporal_context']
            if 'day' in temporal and metadata.get('temporal_context', {}).get('days_of_week'):
                if temporal['day'] in metadata['temporal_context']['days_of_week']:
                    relevance_signals.append(f"Relevan dengan hari: {temporal['day']}")
        
        if relevance_signals:
            metadata['relevance_explanation'] = ' | '.join(relevance_signals)
            chunk['metadata'] = metadata
        
        return chunk
    
    def build_enhanced_context(
        self,
        chunks: List[Dict[str, Any]],
        question: str,
        intent_info: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build enhanced context string for LLM with rich metadata
        
        Args:
            chunks: Enhanced chunks
            question: User question
            intent_info: Intent classification
            
        Returns:
            Formatted context string
        """
        context_parts = []
        
        # Add intent information
        if intent_info:
            intent_summary = f"""
=== ANALISIS PERTANYAAN ===
Jenis Pertanyaan: {intent_info.get('primary_intent', 'general').upper()}
Tipe: {intent_info.get('question_type', 'statement')}
Confidence: {intent_info.get('confidence', 0.5):.0%}
"""
            if intent_info.get('temporal_context'):
                intent_summary += f"Konteks Temporal: {intent_info['temporal_context']}\n"
            
            context_parts.append(intent_summary)
        
        # Add chunks with enhanced metadata
        context_parts.append("\n=== DOKUMEN PENDUKUNG ===\n")
        
        for i, chunk in enumerate(chunks, 1):
            metadata = chunk.get('metadata', {})
            text = chunk.get('text', '')
            
            # Build chunk header
            header_parts = []
            
            # Source indicator
            if chunk.get('is_reference'):
                header_parts.append("📎 REFERENSI")
            else:
                header_parts.append("📄 DOKUMEN UTAMA")
            
            # Hierarchy
            if metadata.get('hierarchy_path'):
                header_parts.append(metadata['hierarchy_path'])
            
            # Document info
            doc_info = []
            if metadata.get('document_type'):
                doc_info.append(metadata['document_type'])
            if metadata.get('document_number'):
                doc_info.append(metadata['document_number'])
            if doc_info:
                header_parts.append(' '.join(doc_info))
            
            header = f"[{i}] " + " | ".join(header_parts)
            
            # Add relevance explanation
            if metadata.get('relevance_explanation'):
                header += f"\nRelevansi: {metadata['relevance_explanation']}"
            
            # Add temporal context if present
            if metadata.get('temporal_context'):
                temporal = metadata['temporal_context']
                temporal_str = []
                if temporal.get('days_of_week'):
                    temporal_str.append(f"Hari: {', '.join(temporal['days_of_week'])}")
                if temporal.get('durations'):
                    temporal_str.append(f"Durasi: {', '.join(temporal['durations'][:2])}")
                if temporal_str:
                    header += f"\nKonteks Waktu: {' | '.join(temporal_str)}"
            
            # Add definitions if present
            if metadata.get('definitions'):
                header += f"\n💡 Mengandung {len(metadata['definitions'])} definisi"
            
            # Build full chunk entry
            chunk_entry = f"{header}\n\n{text}\n"
            context_parts.append(chunk_entry)
            context_parts.append("---\n")
        
        return "\n".join(context_parts)


# Global instance
context_enhancer = ContextEnhancer()

