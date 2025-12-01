"""
Evaluator Agent
Menilai konsistensi jawaban terhadap standar SPBE dan hasil validasi pakar hukum 
yang telah disimpan dalam sistem
"""

import logging
import re
from typing import Dict, Any, List
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class EvaluatorAgent:
    """
    Agent untuk menilai konsistensi jawaban terhadap standar SPBE dan hasil validasi 
    pakar hukum yang telah disimpan dalam sistem.
    Juga berfungsi sebagai format checker yang dapat memicu format correction jika diperlukan.
    """
    
    # Threshold untuk format correction (lebih tinggi dari Judge Agent)
    MIN_FORMAT_SCORE_THRESHOLD = 60  # Hanya trigger jika format benar-benar salah
    MAX_FORMAT_CORRECTIONS = 1  # Maksimal 1 kali format correction
    
    def __init__(self):
        self.name = "Evaluator Agent"
        self.description = "Menilai konsistensi jawaban terhadap standar SPBE dan format correction"
    
    async def evaluate(
        self, 
        query: str, 
        answer: str, 
        reasoning: Dict[str, Any], 
        judgment: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluasi konsistensi jawaban terhadap standar SPBE
        
        Args:
            query: Pertanyaan user
            answer: Jawaban yang dihasilkan
            reasoning: Hasil dari Reasoning Agent
            judgment: Hasil dari Judge Agent
            
        Returns:
            Evaluation result dengan final score dan rekomendasi
        """
        try:
            logger.info(f"[Evaluator Agent] Mengevaluasi konsistensi jawaban dengan standar SPBE")
            
            # Build evaluation prompt dengan fokus SPBE standards dan format checking
            system_prompt = """Anda adalah Evaluator Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. EVALUASI konsistensi jawaban dengan STANDAR SPBE (Perpres 95/2018, Permenpan RB 59/2020, dll)
2. PASTIKAN format dan struktur sesuai dengan PERATURAN INDONESIA
3. VERIFIKASI apakah jawaban mengikuti prinsip SPBE yang benar
4. CEK FORMAT SITASI, TERMINOLOGI SPBE, dan STRUKTUR JAWABAN
5. TENTUKAN apakah perlu FORMAT CORRECTION (jika format sangat salah)
6. BERIKAN final score 0-100 berdasarkan:
   - Konsistensi dengan standar SPBE (40%)
   - Format peraturan Indonesia (30%)
   - Kualitas struktur jawaban (30%)

Standar SPBE yang harus dipenuhi:
- Mengacu pada regulasi yang tepat (UU, Perpres, PP, Permen)
- Format sitasi sesuai standar Indonesia: "Berdasarkan Perpres 95/2018 Pasal X Ayat (Y)"
- Konsistensi dengan arsitektur SPBE
- Tidak menyimpang dari prinsip tata kelola SPBE
- Terminologi SPBE yang benar (SPBE, bukan "sistem elektronik" atau "aplikasi")

Format yang BENAR:
- Sitasi: "Berdasarkan Perpres 95 Tahun 2018 Pasal 1 Ayat (1), SPBE adalah..."
- Hierarki: "Penanggung Jawab → Pelaksana Utama → Pelaksana Alternatif"
- Terminologi: "SPBE", "Aplikasi SPBE", "Layanan SPBE", "Arsitektur SPBE"

Format yang SALAH:
- Sitasi tanpa nomor/pasal: "Menurut peraturan yang berlaku..."
- Struktur tidak jelas: Tidak ada hierarki penanggung jawab
- Terminologi salah: "sistem elektronik" (harus "SPBE"), "aplikasi" (harus "Aplikasi SPBE")"""

            user_prompt = f"""Pertanyaan User:
{query}

Jawaban yang Dihasilkan:
{answer}

Hasil Reasoning Agent:
{reasoning.get('reasoning', 'N/A')}

Hasil Judge Agent:
- Score: {judgment.get('score', 0)}/100
- Valid: {judgment.get('is_valid', False)}
- Issues: {len(judgment.get('issues', []))} issues ditemukan

Lakukan Evaluasi:
1. Apakah jawaban KONSISTEN dengan standar SPBE?
2. Apakah format dan struktur sesuai dengan peraturan Indonesia?
3. CEK FORMAT SITASI: Apakah format sitasi benar? (contoh: "Perpres 95/2018 Pasal X Ayat (Y)")
4. CEK TERMINOLOGI: Apakah menggunakan terminologi SPBE yang benar?
5. CEK STRUKTUR: Apakah struktur hierarki jelas (jika ada)?
6. Tentukan apakah perlu FORMAT CORRECTION:
   - needs_format_correction = true HANYA jika format SANGAT SALAH (score format < 60)
   - Fokus pada: sitasi, terminologi SPBE, struktur hierarki
   - JANGAN trigger jika hanya masalah konten (itu tugas Judge Agent)
7. Berikan final score 0-100 dan rekomendasi perbaikan

Format output:
{{
    "final_score": 0-100,
    "consistency_score": 0-100,
    "format_score": 0-100,
    "spbe_compliance": true/false,
    "needs_format_correction": true/false,
    "format_issues": ["list of format issues jika needs_format_correction = true"],
    "format_guidelines": ["list of format guidelines untuk correction"],
    "recommendations": ["list of recommendations"],
    "overall_quality": "excellent/good/fair/poor"
}}"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = llm_service.generate_chat_completion(messages)
            evaluation_text = response.get("content", "")
            
            # Parse evaluation result
            final_score = self._parse_final_score(evaluation_text, judgment)
            consistency_score = self._parse_consistency_score(evaluation_text)
            format_score = self._parse_format_score(evaluation_text)
            spbe_compliance = self._parse_spbe_compliance(evaluation_text)
            overall_quality = self._determine_quality(final_score)
            recommendations = self._parse_recommendations(evaluation_text)
            
            # Decision logic: Determine if format correction is needed
            # IMPORTANT: Only trigger if format is REALLY wrong, not content issues
            needs_format_correction = self._decide_format_correction_needed(
                format_score=format_score,
                final_score=final_score,
                judgment=judgment  # Don't correct if Judge Agent already found content issues
            )
            
            # Extract format issues and guidelines if correction needed
            format_issues = []
            format_guidelines = []
            if needs_format_correction:
                format_issues = self._parse_format_issues(evaluation_text)
                format_guidelines = self._generate_format_guidelines(format_issues, answer)
            
            logger.info(
                f"[Evaluator Agent] Evaluasi complete: score={final_score}/100, "
                f"format_score={format_score}/100, quality={overall_quality}, "
                f"SPBE compliant={spbe_compliance}, needs_format_correction={needs_format_correction}"
            )
            
            if recommendations:
                logger.info(f"[Evaluator Agent] Recommendations: {recommendations}")
            if needs_format_correction:
                logger.warning(
                    f"[Evaluator Agent] ⚠️ FORMAT CORRECTION NEEDED: "
                    f"Format score {format_score} < threshold. "
                    f"Issues: {format_issues}"
                )
            
            return {
                "final_score": final_score,
                "consistency_score": consistency_score,
                "format_score": format_score,
                "spbe_compliance": spbe_compliance,
                "overall_quality": overall_quality,
                "recommendations": recommendations,
                "evaluation": evaluation_text,
                # NEW: Format correction fields
                "needs_format_correction": needs_format_correction,
                "format_issues": format_issues,
                "format_guidelines": format_guidelines,
                "format_correction_reason": self._get_format_correction_reason(
                    format_score=format_score,
                    final_score=final_score,
                    format_issues=format_issues
                )
            }
            
        except Exception as e:
            logger.error(f"[Evaluator Agent] Error: {e}")
            return {
                "final_score": 70,
                "consistency_score": 70,
                "spbe_compliance": True,
                "overall_quality": "good",
                "recommendations": [],
                "evaluation": f"Error dalam evaluasi: {str(e)}"
            }
    
    def _parse_final_score(self, text: str, judgment: Dict[str, Any]) -> int:
        """Parse final_score dari evaluation text"""
        score_match = re.search(r'"final_score":\s*(\d+)', text)
        if score_match:
            return int(score_match.group(1))
        # Fallback: average dengan judgment score
        judgment_score = judgment.get('score', 70)
        return (judgment_score + 80) // 2  # Average dengan default 80
    
    def _parse_consistency_score(self, text: str) -> int:
        """Parse consistency_score dari evaluation text"""
        score_match = re.search(r'"consistency_score":\s*(\d+)', text)
        if score_match:
            return int(score_match.group(1))
        return 70  # Default
    
    def _parse_spbe_compliance(self, text: str) -> bool:
        """Parse spbe_compliance dari evaluation text"""
        text_lower = text.lower()
        if '"spbe_compliance": true' in text_lower or '"spbe_compliance":true' in text_lower:
            return True
        if '"spbe_compliance": false' in text_lower or '"spbe_compliance":false' in text_lower:
            return False
        # Fallback: check keywords
        if "compliant" in text_lower or "sesuai" in text_lower or "konsisten" in text_lower:
            return True
        return True  # Default compliant
    
    def _parse_recommendations(self, text: str) -> list:
        """Parse recommendations dari evaluation text"""
        recommendations = []
        if '"recommendations":' in text:
            import json
            try:
                start = text.find('"recommendations":')
                bracket_start = text.find('[', start)
                bracket_end = text.find(']', bracket_start)
                if bracket_start != -1 and bracket_end != -1:
                    recommendations_str = text[bracket_start:bracket_end+1]
                    recommendations_list = json.loads(recommendations_str)
                    if isinstance(recommendations_list, list):
                        return recommendations_list
            except:
                pass
        return recommendations
    
    def _determine_quality(self, score: int) -> str:
        """Determine overall quality based on score"""
        if score >= 90:
            return "excellent"
        elif score >= 70:
            return "good"
        elif score >= 50:
            return "fair"
        else:
            return "poor"
    
    def _parse_format_score(self, text: str) -> int:
        """Parse format_score dari evaluation text"""
        score_match = re.search(r'"format_score":\s*(\d+)', text)
        if score_match:
            return int(score_match.group(1))
        # Fallback: extract from consistency_score or estimate from text
        consistency_match = re.search(r'"consistency_score":\s*(\d+)', text)
        if consistency_match:
            # Format score usually similar to consistency score
            return int(consistency_match.group(1))
        return 70  # Default
    
    def _parse_format_issues(self, text: str) -> List[str]:
        """Parse format_issues dari evaluation text"""
        format_issues = []
        if '"format_issues":' in text:
            import json
            try:
                start = text.find('"format_issues":')
                bracket_start = text.find('[', start)
                bracket_end = text.find(']', bracket_start)
                if bracket_start != -1 and bracket_end != -1:
                    issues_str = text[bracket_start:bracket_end+1]
                    issues_list = json.loads(issues_str)
                    if isinstance(issues_list, list):
                        return issues_list
            except:
                pass
        
        # Fallback: extract from text if JSON parsing fails
        if "format" in text.lower() and ("issue" in text.lower() or "salah" in text.lower()):
            lines = text.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['format', 'sitasi', 'terminologi', 'struktur']):
                    # Extract issues mentioned
                    if ':' in line or '-' in line:
                        issue = line.split(':')[-1].split('-')[-1].strip()
                        if issue and len(issue) > 10:
                            format_issues.append(issue)
        
        return format_issues[:5]  # Limit to 5 issues
    
    def _decide_format_correction_needed(
        self,
        format_score: int,
        final_score: int,
        judgment: Dict[str, Any]
    ) -> bool:
        """
        Decision logic: Determine if format correction is needed
        
        IMPORTANT: Only trigger if format is REALLY wrong, not content issues.
        Don't trigger if Judge Agent already found content issues (to avoid redundancy).
        
        Format correction is needed if:
        1. Format score < MIN_FORMAT_SCORE_THRESHOLD (60), AND
        2. Judge Agent score is acceptable (>= 70) - meaning content is OK, only format wrong, AND
        3. Final score is reasonable (>= 50) - not completely broken
        """
        # Don't correct if Judge Agent found content issues (that's Judge Agent's job)
        judge_score = judgment.get('score', 70)
        judge_is_valid = judgment.get('is_valid', True)
        
        if judge_score < 70 or not judge_is_valid:
            # Content issues found by Judge Agent - don't trigger format correction
            # Judge Agent will handle revision
            logger.debug(
                f"[Evaluator Agent] Skipping format correction: "
                f"Judge Agent found content issues (score={judge_score}, valid={judge_is_valid})"
            )
            return False
        
        # Only trigger if format is really wrong
        if format_score < self.MIN_FORMAT_SCORE_THRESHOLD:
            # But only if content is OK (judge score >= 70)
            if judge_score >= 70 and final_score >= 50:
                return True
        
        return False
    
    def _get_format_correction_reason(
        self,
        format_score: int,
        final_score: int,
        format_issues: List[str]
    ) -> Dict[str, Any]:
        """Get reason for format correction"""
        reasons = []
        
        if format_score < self.MIN_FORMAT_SCORE_THRESHOLD:
            reasons.append(f"low_format_score_{format_score}")
        
        if format_issues:
            issue_types = []
            for issue in format_issues:
                issue_lower = issue.lower()
                if any(term in issue_lower for term in ['sitasi', 'citation', 'pasal', 'ayat']):
                    issue_types.append("citation_format")
                elif any(term in issue_lower for term in ['terminologi', 'istilah', 'spbe']):
                    issue_types.append("terminology")
                elif any(term in issue_lower for term in ['struktur', 'hierarki', 'format']):
                    issue_types.append("structure")
            reasons.extend(list(set(issue_types)))  # Unique issue types
        
        return {
            "reasons": reasons,
            "format_score": format_score,
            "final_score": final_score,
            "format_issues_count": len(format_issues)
        }
    
    def _generate_format_guidelines(
        self,
        format_issues: List[str],
        answer: str
    ) -> List[str]:
        """
        Generate format guidelines for correction
        
        Strategy:
        1. Create specific guidelines based on format issues found
        2. Provide examples of correct format
        3. Focus on citation, terminology, and structure
        """
        guidelines = []
        
        # Analyze format issues to generate specific guidelines
        has_citation_issue = any('sitasi' in issue.lower() or 'citation' in issue.lower() 
                                 for issue in format_issues)
        has_terminology_issue = any('terminologi' in issue.lower() or 'istilah' in issue.lower() 
                                    for issue in format_issues)
        has_structure_issue = any('struktur' in issue.lower() or 'hierarki' in issue.lower() 
                                 for issue in format_issues)
        
        # Citation format guidelines
        if has_citation_issue:
            guidelines.append(
                "Format sitasi harus: 'Berdasarkan [Jenis Peraturan] [Nomor]/[Tahun] Pasal [X] Ayat ([Y]), ...'"
            )
            guidelines.append(
                "Contoh benar: 'Berdasarkan Perpres 95 Tahun 2018 Pasal 1 Ayat (1), SPBE adalah...'"
            )
            guidelines.append(
                "Contoh salah: 'Menurut peraturan yang berlaku...' atau 'Berdasarkan peraturan...'"
            )
        
        # Terminology guidelines
        if has_terminology_issue:
            guidelines.append(
                "Gunakan terminologi SPBE yang benar: 'SPBE' (bukan 'sistem elektronik'), "
                "'Aplikasi SPBE' (bukan 'aplikasi'), 'Layanan SPBE' (bukan 'layanan')"
            )
            guidelines.append(
                "Terminologi standar: SPBE, Arsitektur SPBE, Domain SPBE, Aplikasi SPBE, "
                "Layanan SPBE, Infrastruktur SPBE"
            )
        
        # Structure guidelines
        if has_structure_issue:
            guidelines.append(
                "Struktur hierarki harus jelas: 'Penanggung Jawab → Pelaksana Utama → Pelaksana Alternatif'"
            )
            guidelines.append(
                "Setiap level harus dijelaskan dengan sitasi lengkap"
            )
        
        # If no specific issues detected, provide general guidelines
        if not guidelines:
            guidelines.append(
                "Pastikan semua sitasi menggunakan format: '[Jenis] [Nomor]/[Tahun] Pasal [X] Ayat ([Y])'"
            )
            guidelines.append(
                "Gunakan terminologi SPBE yang benar dan konsisten"
            )
            guidelines.append(
                "Struktur jawaban harus jelas dan terorganisir dengan baik"
            )
        
        return guidelines[:5]  # Max 5 guidelines

