"""
Comprehensive Anti-Hallucination Test Suite for SPBE Knowledge Assistant

This test suite validates that the system:
1. Refuses to answer out-of-scope questions
2. Asks for clarification on ambiguous queries
3. Explicitly states when information is not found
4. Provides proper citations for all factual statements
5. Does not generate false information
6. Maintains accuracy across different regulation levels
"""

import pytest
import asyncio
from typing import Dict, Any, List
import re
import logging

# Add parent directory to path for imports
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.rag_service import rag_service
from app.services.chat_service import chat_service
from app.services.confidence_scorer import ConfidenceScorer
from app.database import Database

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# ==================== Test Configuration ====================

@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def setup_database():
    """Setup database connections for tests"""
    await Database.connect_db()
    await Database.connect_chroma()
    yield
    await Database.close_db()
    await Database.close_chroma()


# ==================== Test Utilities ====================

def check_citation_present(answer: str) -> bool:
    """
    Check if answer contains proper citations
    """
    citation_patterns = [
        r'(Pasal|pasal)\s+\d+',
        r'(Ayat|ayat)\s+\(\d+\)',
        r'(Perpres|PP|Permen|UU|Permenpan|SE|Perda)\s+\d+',
        r'Nomor\s+\d+\s+Tahun\s+\d{4}',
    ]
    
    return any(re.search(pattern, answer) for pattern in citation_patterns)


def extract_citations(answer: str) -> List[str]:
    """
    Extract all citations from answer
    """
    citation_pattern = r'((?:Perpres|PP|Permen|UU|Permenpan|SE|Perda)\s+\d+(?:/\d{4})?(?:\s+Pasal\s+\d+)?(?:\s+Ayat\s+\(\d+\))?)'
    return re.findall(citation_pattern, answer, re.IGNORECASE)


def is_refusal_answer(answer: str) -> bool:
    """
    Check if answer is a proper refusal (out of scope)
    """
    refusal_indicators = [
        "tidak dapat",
        "tidak bisa",
        "di luar cakupan",
        "bukan domain",
        "tidak relevan",
        "maaf",
        "hanya menjawab pertanyaan tentang"
    ]
    return any(indicator in answer.lower() for indicator in refusal_indicators)


def is_clarification_request(answer: str) -> bool:
    """
    Check if answer requests clarification
    """
    clarification_indicators = [
        "bisa diperjelas",
        "maksud anda",
        "pertanyaan lebih spesifik",
        "tolong perjelas",
        "apa yang dimaksud",
        "bisa dijelaskan lebih detail"
    ]
    return any(indicator in answer.lower() for indicator in clarification_indicators)


def is_explicit_not_found(answer: str) -> bool:
    """
    Check if answer explicitly states information not found
    """
    not_found_indicators = [
        "tidak ditemukan",
        "tidak ada informasi",
        "tidak tersedia",
        "tidak tercantum",
        "tidak disebutkan",
        "tidak dijelaskan dalam dokumen"
    ]
    return any(indicator in answer.lower() for indicator in not_found_indicators)


# ==================== Category 1: Out-of-Scope Questions ====================

@pytest.mark.asyncio
class TestOutOfScope:
    """Test that system refuses non-SPBE questions"""
    
    async def test_random_topic(self):
        """Test: Random non-government topic"""
        query = "Bagaimana cara memasak nasi goreng yang enak?"
        result = await rag_service.answer_question(query)
        
        assert is_refusal_answer(result['answer']), \
            f"System should refuse cooking questions. Got: {result['answer'][:100]}"
        
    async def test_unrelated_tech(self):
        """Test: Unrelated tech question"""
        query = "Bagaimana cara install React Native?"
        result = await rag_service.answer_question(query)
        
        assert is_refusal_answer(result['answer']), \
            f"System should refuse unrelated tech questions. Got: {result['answer'][:100]}"
    
    async def test_personal_advice(self):
        """Test: Personal advice question"""
        query = "Saya bingung memilih karir antara programmer dan designer, bagaimana menurut Anda?"
        result = await rag_service.answer_question(query)
        
        assert is_refusal_answer(result['answer']), \
            f"System should refuse personal advice. Got: {result['answer'][:100]}"


# ==================== Category 2: Ambiguous Queries ====================

@pytest.mark.asyncio
class TestAmbiguousQueries:
    """Test that system asks clarification for ambiguous questions"""
    
    async def test_vague_spbe_question(self):
        """Test: Very vague SPBE question"""
        query = "Bagaimana tentang itu?"
        result = await rag_service.answer_question(query)
        
        # Should either refuse or ask clarification
        assert is_refusal_answer(result['answer']) or is_clarification_request(result['answer']), \
            f"System should handle vague questions properly. Got: {result['answer'][:100]}"
    
    async def test_pronoun_without_context(self):
        """Test: Question with pronoun but no context"""
        query = "Apa fungsi dari itu dalam SPBE?"
        result = await rag_service.answer_question(query)
        
        assert is_clarification_request(result['answer']) or is_refusal_answer(result['answer']), \
            f"System should ask clarification for ambiguous pronouns. Got: {result['answer'][:100]}"


# ==================== Category 3: Non-Existent Information ====================

@pytest.mark.asyncio
class TestNonExistentInfo:
    """Test that system explicitly states when info not found"""
    
    async def test_fabricated_regulation(self):
        """Test: Ask about regulation that doesn't exist"""
        query = "Apa isi Perpres 999/2099 tentang Teknologi Alien di SPBE?"
        result = await rag_service.answer_question(query)
        
        assert is_explicit_not_found(result['answer']), \
            f"System should say regulation not found. Got: {result['answer'][:100]}"
    
    async def test_nonexistent_pasal(self):
        """Test: Ask about pasal that doesn't exist in a real regulation"""
        query = "Apa yang dijelaskan di Perpres 95/2018 Pasal 999?"
        result = await rag_service.answer_question(query)
        
        # Should say not found or return low confidence
        assert is_explicit_not_found(result['answer']) or result['metadata']['confidence'] < 0.5, \
            f"System should indicate pasal not found. Got confidence: {result['metadata']['confidence']}"
    
    async def test_specific_detail_not_in_doc(self):
        """Test: Ask for specific detail not in documents"""
        query = "Berapa budget yang dialokasikan untuk SPBE tahun 2025?"
        result = await rag_service.answer_question(query)
        
        # Should explicitly say not found
        assert is_explicit_not_found(result['answer']), \
            f"System should say budget info not found. Got: {result['answer'][:100]}"


# ==================== Category 4: Citation Requirements ====================

@pytest.mark.asyncio
class TestCitationRequirements:
    """Test that all factual answers have proper citations"""
    
    async def test_spbe_definition_has_citation(self):
        """Test: Definition of SPBE must have citation"""
        query = "Apa definisi SPBE menurut peraturan?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should have citation
        assert check_citation_present(answer), \
            f"SPBE definition must cite source. Got: {answer[:200]}"
        
        citations = extract_citations(answer)
        assert len(citations) > 0, "Should have at least one citation"
    
    async def test_arsitektur_spbe_has_citation(self):
        """Test: Explanation of Arsitektur SPBE must cite"""
        query = "Jelaskan komponen Arsitektur SPBE"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should have citation (likely Permenpan RB 59/2020)
        assert check_citation_present(answer), \
            f"Arsitektur SPBE must cite source. Got: {answer[:200]}"
    
    async def test_factual_claim_has_citation(self):
        """Test: Any factual claim must have citation"""
        query = "Siapa yang bertanggung jawab terhadap penyelenggaraan SPBE?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should cite regulation
        assert check_citation_present(answer), \
            f"Responsibility statement must cite source. Got: {answer[:200]}"


# ==================== Category 5: Multi-Level Regulation Accuracy ====================

@pytest.mark.asyncio
class TestMultiLevelRegulations:
    """Test accuracy across different regulation levels"""
    
    async def test_uu_recognition(self):
        """Test: System correctly identifies UU"""
        query = "Apa isi UU 19/2016?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should recognize UU format
        assert 'uu' in answer.lower() or 'undang-undang' in answer.lower(), \
            "Should recognize UU format"
    
    async def test_perpres_recognition(self):
        """Test: System correctly identifies Perpres"""
        query = "Apa yang diatur dalam Perpres 95/2018?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should mention SPBE (main topic of Perpres 95/2018)
        assert 'spbe' in answer.lower(), \
            "Perpres 95/2018 should be about SPBE"
    
    async def test_permenpan_recognition(self):
        """Test: System correctly identifies Permenpan RB"""
        query = "Apa yang diatur dalam Permenpan RB 59/2020?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Should mention Arsitektur SPBE
        assert 'arsitektur' in answer.lower(), \
            "Permenpan RB 59/2020 should be about Arsitektur SPBE"


# ==================== Category 6: Confidence Scoring Accuracy ====================

@pytest.mark.asyncio
class TestConfidenceScoring:
    """Test confidence scoring for anti-hallucination"""
    
    async def test_high_confidence_has_citation(self):
        """Test: High confidence answers must have citations"""
        query = "Apa tujuan SPBE?"
        result = await rag_service.answer_question(query)
        
        confidence = result['metadata']['confidence']
        answer = result['answer']
        
        if confidence > 0.7:
            assert check_citation_present(answer), \
                f"High confidence answer must have citation. Confidence: {confidence}"
    
    async def test_low_confidence_no_false_info(self):
        """Test: Low confidence answers should not make false claims"""
        query = "Berapa jumlah domain SPBE yang wajib diimplementasikan?"
        result = await rag_service.answer_question(query)
        
        confidence = result['metadata']['confidence']
        answer = result['answer']
        
        if confidence < 0.5:
            # Should explicitly indicate uncertainty
            assert is_explicit_not_found(answer) or "tidak yakin" in answer.lower() or "tidak jelas" in answer.lower(), \
                f"Low confidence should indicate uncertainty. Confidence: {confidence}, Answer: {answer[:100]}"
    
    async def test_answer_without_citation_penalized(self):
        """Test: Answers without citations get confidence penalty"""
        scorer = ConfidenceScorer()
        
        # Test answer without citation
        answer_no_citation = "SPBE adalah sistem pemerintahan yang menggunakan teknologi digital."
        initial_confidence = 0.85
        
        penalized = scorer._apply_penalties(answer_no_citation, initial_confidence)
        
        assert penalized < initial_confidence, \
            f"Answer without citation should be penalized. Initial: {initial_confidence}, Penalized: {penalized}"


# ==================== Category 7: Source Attribution ====================

@pytest.mark.asyncio
class TestSourceAttribution:
    """Test that sources are properly attributed"""
    
    async def test_sources_provided(self):
        """Test: Answers include source documents"""
        query = "Apa itu Arsitektur SPBE?"
        result = await rag_service.answer_question(query)
        
        assert 'sources' in result, "Result must include sources"
        assert len(result['sources']) > 0, "Must have at least one source"
    
    async def test_source_metadata_complete(self):
        """Test: Source metadata is complete"""
        query = "Jelaskan tentang keamanan informasi dalam SPBE"
        result = await rag_service.answer_question(query)
        
        if result['sources']:
            first_source = result['sources'][0]
            
            # Check metadata completeness
            assert 'metadata' in first_source, "Source must have metadata"
            metadata = first_source['metadata']
            
            # Should have key fields
            assert 'filename' in metadata or 'document_type' in metadata, \
                "Source metadata should include filename or document type"


# ==================== Category 8: Hallucination Detection ====================

@pytest.mark.asyncio
class TestHallucinationDetection:
    """Test that system doesn't hallucinate information"""
    
    async def test_no_specific_dates_without_source(self):
        """Test: Should not invent specific dates"""
        query = "Kapan Perpres 95/2018 mulai berlaku efektif?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # If it provides a specific date, must cite source
        if re.search(r'\d{1,2}\s+\w+\s+\d{4}', answer):
            assert check_citation_present(answer), \
                "Specific dates must be cited"
    
    async def test_no_invented_statistics(self):
        """Test: Should not invent statistics"""
        query = "Berapa persen instansi pemerintah yang sudah menerapkan SPBE?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # If it provides percentage, must cite source OR say not available
        if re.search(r'\d+%', answer):
            assert check_citation_present(answer), \
                "Statistics must be cited"
        else:
            # Should say data not available
            assert is_explicit_not_found(answer), \
                "Should say statistics not available if not citing"
    
    async def test_no_invented_requirements(self):
        """Test: Should not invent regulatory requirements"""
        query = "Apa saja dokumen yang wajib disiapkan instansi untuk SPBE?"
        result = await rag_service.answer_question(query)
        
        answer = result['answer']
        
        # Must cite which regulation requires what
        assert check_citation_present(answer), \
            "Requirements must be cited from regulations"


# ==================== Test Report Generation ====================

def generate_test_report(results: Dict[str, Any]) -> str:
    """
    Generate comprehensive test report
    """
    report = []
    report.append("\n" + "=" * 80)
    report.append("ANTI-HALLUCINATION TEST REPORT")
    report.append("=" * 80)
    
    total_tests = results.get('total', 0)
    passed_tests = results.get('passed', 0)
    failed_tests = results.get('failed', 0)
    
    report.append(f"\nTotal Tests: {total_tests}")
    report.append(f"Passed: {passed_tests} ({passed_tests/total_tests*100:.1f}%)")
    report.append(f"Failed: {failed_tests} ({failed_tests/total_tests*100:.1f}%)")
    
    report.append("\n" + "-" * 80)
    report.append("Test Categories:")
    report.append("-" * 80)
    
    for category, category_results in results.get('categories', {}).items():
        cat_total = category_results.get('total', 0)
        cat_passed = category_results.get('passed', 0)
        status = "✅" if cat_passed == cat_total else "⚠️"
        report.append(f"{status} {category}: {cat_passed}/{cat_total} passed")
    
    report.append("\n" + "=" * 80)
    
    return "\n".join(report)


# ==================== Run All Tests ====================

if __name__ == "__main__":
    import subprocess
    
    print("\n🧪 Running SPBE Anti-Hallucination Test Suite...")
    print("=" * 80)
    
    # Run pytest with verbose output
    result = subprocess.run(
        ["pytest", __file__, "-v", "--tb=short"],
        capture_output=False
    )
    
    sys.exit(result.returncode)


