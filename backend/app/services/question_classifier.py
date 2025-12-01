"""
Question Intent Classification Service
Classifies user questions to provide context-aware retrieval and generation
"""

import re
from typing import Dict, Any, List, Optional
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class QuestionIntent(Enum):
    """Types of questions users can ask"""
    DEFINITION = "definition"  # "Apa itu PDH?"
    EXPLANATION = "explanation"  # "Jelaskan tentang..."
    PROCEDURE = "procedure"  # "Bagaimana cara...", "Prosedur..."
    REQUIREMENT = "requirement"  # "Apa syarat...", "Persyaratan..."
    COMPARISON = "comparison"  # "Perbedaan antara...", "Bandingkan..."
    SPECIFIC_ARTICLE = "specific_article"  # "Pasal 10 ayat (2)..."
    PROHIBITION = "prohibition"  # "Apa yang dilarang...", "Bolehkah..."
    OBLIGATION = "obligation"  # "Apa yang wajib...", "Kewajiban..."
    SANCTION = "sanction"  # "Sanksi...", "Hukuman..."
    TEMPORAL = "temporal"  # "Kapan...", "Berapa lama..."
    WHO = "who"  # "Siapa yang...", "Kepada siapa..."
    WHERE = "where"  # "Di mana...", "Dimana..."
    WHY = "why"  # "Mengapa...", "Kenapa..."
    LIST = "list"  # "Sebutkan...", "Daftar..."
    GENERAL = "general"  # Catch-all


class QuestionClassifier:
    """
    Classify user questions to understand intent and provide better context
    
    Benefits:
    1. Better retrieval (query expansion based on intent)
    2. Better generation (prompt adaptation)
    3. Better evaluation (intent-specific metrics)
    """
    
    # Pattern definitions for each intent
    INTENT_PATTERNS = {
        QuestionIntent.DEFINITION: [
            r'\b(apa itu|apakah|definisi|pengertian|maksud|arti)\b',
        ],
        QuestionIntent.EXPLANATION: [
            r'\b(jelaskan|bagaimana|cara|uraikan|rinci|detail)\b',
        ],
        QuestionIntent.PROCEDURE: [
            r'\b(prosedur|tata cara|langkah|mekanisme|proses|bagaimana cara)\b',
        ],
        QuestionIntent.REQUIREMENT: [
            r'\b(syarat|persyaratan|ketentuan|kriteria|harus memenuhi)\b',
        ],
        QuestionIntent.COMPARISON: [
            r'\b(perbedaan|bandingkan|dibandingkan|berbeda|versus|vs)\b',
        ],
        QuestionIntent.SPECIFIC_ARTICLE: [
            r'\b(pasal\s+\d+|ayat\s+\(\d+\)|bab\s+[IVXLCDM]+|bagian\s+\w+)\b',
        ],
        QuestionIntent.PROHIBITION: [
            r'\b(dilarang|larangan|tidak boleh|pantangan|tidak diperkenankan|tidak diizinkan)\b',
        ],
        QuestionIntent.OBLIGATION: [
            r'\b(wajib|harus|kewajiban|diwajibkan|berkewajiban)\b',
        ],
        QuestionIntent.SANCTION: [
            r'\b(sanksi|hukuman|denda|pidana|pelanggaran)\b',
        ],
        QuestionIntent.TEMPORAL: [
            r'\b(kapan|berapa lama|tanggal|periode|waktu|masa|deadline|batas waktu)\b',
        ],
        QuestionIntent.WHO: [
            r'\b(siapa|kepada siapa|pihak mana|lembaga mana)\b',
        ],
        QuestionIntent.WHERE: [
            r'\b(di mana|dimana|lokasi|tempat)\b',
        ],
        QuestionIntent.WHY: [
            r'\b(mengapa|kenapa|alasan|sebab|karena apa)\b',
        ],
        QuestionIntent.LIST: [
            r'\b(sebutkan|daftar|list|berapa banyak|ada berapa)\b',
        ],
    }
    
    def __init__(self):
        """Initialize question classifier"""
        pass
    
    def classify(self, question: str) -> Dict[str, Any]:
        """
        Classify question intent
        
        Args:
            question: User question
            
        Returns:
            Dict with intent, confidence, and metadata
        """
        question_lower = question.lower()
        
        # Check each intent pattern
        intent_scores = {}
        
        for intent, patterns in self.INTENT_PATTERNS.items():
            score = 0
            matched_patterns = []
            
            for pattern in patterns:
                matches = re.findall(pattern, question_lower, re.IGNORECASE)
                if matches:
                    score += len(matches)
                    matched_patterns.append(pattern)
            
            if score > 0:
                intent_scores[intent] = {
                    'score': score,
                    'patterns': matched_patterns
                }
        
        # Determine primary intent
        if not intent_scores:
            primary_intent = QuestionIntent.GENERAL
            confidence = 0.5
        else:
            # Get intent with highest score
            primary_intent = max(intent_scores, key=lambda x: intent_scores[x]['score'])
            max_score = intent_scores[primary_intent]['score']
            total_score = sum(data['score'] for data in intent_scores.values())
            confidence = max_score / total_score if total_score > 0 else 0.5
        
        # Build result
        result = {
            'primary_intent': primary_intent.value,
            'confidence': round(confidence, 2),
            'all_intents': {intent.value: data['score'] for intent, data in intent_scores.items()},
            'is_multi_intent': len(intent_scores) > 1,
            'question_type': self._get_question_type(question_lower),
            'has_specific_reference': self._has_legal_reference(question_lower),
            'temporal_context': self._extract_temporal_context(question_lower)
        }
        
        logger.info(f"Question classified: {primary_intent.value} (confidence: {confidence:.2f})")
        return result
    
    def _get_question_type(self, question: str) -> str:
        """Detect question type (what, how, when, etc.)"""
        question_words = {
            'apa': 'what',
            'apakah': 'yes_no',
            'bagaimana': 'how',
            'kapan': 'when',
            'di mana': 'where',
            'dimana': 'where',
            'mengapa': 'why',
            'kenapa': 'why',
            'siapa': 'who',
            'berapa': 'how_many'
        }
        
        for word, qtype in question_words.items():
            if question.startswith(word):
                return qtype
        
        return 'statement'
    
    def _has_legal_reference(self, question: str) -> bool:
        """Check if question mentions specific legal reference"""
        patterns = [
            r'pasal\s+\d+',
            r'ayat\s+\(\d+\)',
            r'bab\s+[IVXLCDM]+',
            r'bagian\s+\w+',
            r'huruf\s+[a-z]'
        ]
        
        for pattern in patterns:
            if re.search(pattern, question, re.IGNORECASE):
                return True
        
        return False
    
    def _extract_temporal_context(self, question: str) -> Optional[Dict[str, Any]]:
        """Extract temporal information from question"""
        temporal_info = {}
        
        # Days of week
        days = ['senin', 'selasa', 'rabu', 'kamis', 'jumat', 'sabtu', 'minggu']
        for day in days:
            if day in question:
                temporal_info['day'] = day
        
        # Time periods
        periods = ['pagi', 'siang', 'sore', 'malam']
        for period in periods:
            if period in question:
                temporal_info['period'] = period
        
        # Frequency
        frequency_patterns = {
            'setiap': 'every',
            'selalu': 'always',
            'kadang': 'sometimes',
            'sering': 'often'
        }
        
        for pattern, freq in frequency_patterns.items():
            if pattern in question:
                temporal_info['frequency'] = freq
        
        return temporal_info if temporal_info else None
    
    def enhance_query_by_intent(
        self,
        question: str,
        intent_result: Dict[str, Any]
    ) -> str:
        """
        Enhance query based on classified intent
        
        Args:
            question: Original question
            intent_result: Classification result
            
        Returns:
            Enhanced query string
        """
        intent = intent_result['primary_intent']
        enhanced = question
        
        # Intent-specific enhancements
        if intent == QuestionIntent.DEFINITION.value:
            # For definitions, add related terms
            enhanced += " pengertian definisi maksud arti"
        
        elif intent == QuestionIntent.PROCEDURE.value:
            # For procedures, add process-related terms
            enhanced += " prosedur tata cara langkah proses mekanisme"
        
        elif intent == QuestionIntent.REQUIREMENT.value:
            # For requirements, add criteria terms
            enhanced += " syarat persyaratan ketentuan kriteria"
        
        elif intent == QuestionIntent.PROHIBITION.value:
            # For prohibitions, add restriction terms
            enhanced += " dilarang larangan tidak boleh pantangan"
        
        elif intent == QuestionIntent.OBLIGATION.value:
            # For obligations, add duty terms
            enhanced += " wajib harus kewajiban diwajibkan"
        
        elif intent == QuestionIntent.SANCTION.value:
            # For sanctions, add penalty terms
            enhanced += " sanksi hukuman denda pidana pelanggaran"
        
        elif intent == QuestionIntent.LIST.value:
            # For lists, emphasize enumeration
            enhanced += " daftar sebutkan list jenis macam"
        
        # Add temporal context if present
        if intent_result.get('temporal_context'):
            temporal = intent_result['temporal_context']
            if 'day' in temporal:
                enhanced += f" {temporal['day']} hari {temporal['day']}"
        
        logger.info(f"Query enhanced by intent: '{question}' -> '{enhanced}'")
        return enhanced
    
    def get_retrieval_strategy(self, intent_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Suggest retrieval strategy based on intent
        
        Returns:
            Dict with retrieval parameters
        """
        intent = intent_result['primary_intent']
        
        # Intent-specific retrieval strategies
        strategies = {
            QuestionIntent.DEFINITION.value: {
                'top_k': 5,  # Increased for better recall on short queries
                'similarity_threshold': 0.3,  # Lowered for short queries like "apa itu BLPID?"
                'boost_title_chunks': True,  # Boost chunks with definitions
                'prefer_whole_pasal': True  # Prefer complete pasal for context
            },
            QuestionIntent.EXPLANATION.value: {
                'top_k': 5,
                'similarity_threshold': 0.4,
                'enable_reference_resolution': True,
                'prefer_ayat_chunks': False  # Prefer whole pasal for explanation
            },
            QuestionIntent.PROCEDURE.value: {
                'top_k': 7,  # More results to capture all steps
                'similarity_threshold': 0.35,
                'enable_reference_resolution': True,
                'prefer_sequential_chunks': True  # Get consecutive chunks
            },
            QuestionIntent.SPECIFIC_ARTICLE.value: {
                'top_k': 3,
                'similarity_threshold': 0.3,  # Lower threshold, metadata filter is strong
                'use_metadata_filter': True,  # Filter by Pasal/Ayat
                'enable_reference_resolution': True  # Critical for legal refs
            },
            QuestionIntent.LIST.value: {
                'top_k': 10,  # Many results for comprehensive lists
                'similarity_threshold': 0.3,
                'prefer_enumeration_chunks': True
            },
            QuestionIntent.COMPARISON.value: {
                'top_k': 8,
                'similarity_threshold': 0.35,
                'enable_reference_resolution': False,  # Not needed for comparison
                'diverse_results': True  # Get chunks from different sections
            }
        }
        
        # Default strategy
        default = {
            'top_k': 5,
            'similarity_threshold': 0.25,  # Lowered from 0.4 for better recall
            'enable_reference_resolution': True
        }
        
        strategy = strategies.get(intent, default)
        logger.info(f"Retrieval strategy for {intent}: {strategy}")
        return strategy
    
    def adapt_system_prompt(
        self,
        base_prompt: str,
        intent_result: Dict[str, Any]
    ) -> str:
        """
        Adapt system prompt based on question intent
        
        Args:
            base_prompt: Base system prompt
            intent_result: Classification result
            
        Returns:
            Adapted prompt
        """
        intent = intent_result['primary_intent']
        
        # Intent-specific instructions
        intent_instructions = {
            QuestionIntent.DEFINITION.value: """
            
INSTRUKSI KHUSUS (Pertanyaan Definisi):
- Berikan definisi yang jelas dan ringkas di awal
- Sebutkan sumber (Pasal, Ayat) dari definisi
- Jika ada penjelasan tambahan, berikan setelah definisi
- Gunakan format: "X adalah..." atau "X merupakan..."
""",
            QuestionIntent.PROCEDURE.value: """

INSTRUKSI KHUSUS (Pertanyaan Prosedur):
- Jawab dengan langkah-langkah yang terstruktur (1, 2, 3, ...)
- Sebutkan dasar hukum untuk setiap langkah jika relevan
- Urutkan langkah secara kronologis
- Tambahkan catatan penting di akhir jika ada
""",
            QuestionIntent.REQUIREMENT.value: """

INSTRUKSI KHUSUS (Pertanyaan Persyaratan):
- List semua persyaratan dalam bentuk bullet points
- Pisahkan persyaratan wajib dan opsional (jika ada)
- Sebutkan konsekuensi jika persyaratan tidak dipenuhi
- Referensikan pasal/ayat untuk setiap persyaratan
""",
            QuestionIntent.LIST.value: """

INSTRUKSI KHUSUS (Pertanyaan Daftar):
- Berikan jawaban dalam bentuk numbered list atau bullet points
- Pastikan list lengkap dan tidak terlewat
- Jika list panjang, kelompokkan berdasarkan kategori
- Sebutkan total jumlah item di awal atau akhir
""",
            QuestionIntent.COMPARISON.value: """

INSTRUKSI KHUSUS (Pertanyaan Perbandingan):
- Jelaskan perbedaan dalam paragraf yang terstruktur dengan baik
- Gunakan penanda seperti "Perbedaan pertama:", "Perbedaan kedua:", dll
- Highlight perbedaan kunci dengan jelas dalam kalimat lengkap
- Jika ada kesamaan, sebutkan dalam paragraf terpisah
- Berikan kesimpulan singkat di akhir tentang perbedaan utama
- JANGAN gunakan format tabel markdown
""",
            QuestionIntent.SPECIFIC_ARTICLE.value: """

INSTRUKSI KHUSUS (Pertanyaan Pasal Spesifik):
- Kutip teks pasal/ayat secara lengkap di awal
- Berikan penjelasan/interpretasi setelah kutipan
- Jika ada referensi ke pasal lain, jelaskan hubungannya
- Gunakan format: "Pasal X Ayat (Y) menyatakan: [kutipan]. Hal ini berarti..."
"""
        }
        
        # Add intent-specific instruction
        instruction = intent_instructions.get(intent, "")
        adapted_prompt = base_prompt + instruction
        
        return adapted_prompt


# Global instance
question_classifier = QuestionClassifier()

