"""
Judge Agent
Melakukan verifikasi terhadap hasil reasoning untuk memastikan bahwa argumen 
yang dihasilkan selaras dengan sumber hukum yang valid.
Sekarang juga berfungsi sebagai decision maker yang dapat memicu revisi jika score rendah.
"""

import logging
import re
from typing import List, Dict, Any, Optional
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class JudgeAgent:
    """
    Agent untuk melakukan verifikasi terhadap hasil reasoning untuk memastikan 
    bahwa argumen yang dihasilkan selaras dengan sumber hukum yang valid.
    
    Juga berfungsi sebagai decision maker yang dapat:
    - Memutuskan apakah jawaban perlu direvisi
    - Menentukan query untuk Additional Retrieval jika diperlukan
    """
    
    # Threshold untuk decision making
    MIN_SCORE_THRESHOLD = 70  # Score minimum untuk approve tanpa revisi
    
    def __init__(self):
        self.name = "Judge Agent"
        self.description = "Verifikasi hasil reasoning terhadap sumber hukum yang valid dan decision maker untuk revisi"
    
    async def judge(
        self, 
        query: str, 
        answer: str, 
        chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Verifikasi apakah jawaban selaras dengan sumber hukum yang valid
        
        Args:
            query: Pertanyaan user
            answer: Jawaban yang dihasilkan
            chunks: Source chunks dari Retriever Agent
            
        Returns:
            Judgment result dengan score validitas dan verifikasi
        """
        try:
            logger.info(f"[Judge Agent] Memverifikasi jawaban terhadap {len(chunks)} sumber hukum")
            
            # Build daftar sumber hukum dengan pasal/ayat
            source_citations = []
            source_details = []
            
            for chunk in chunks[:10]:
                metadata = chunk.get('metadata', {})
                text = chunk.get('text', '')[:300]  # Preview text
                
                citation_parts = []
                if metadata.get('document_type'):
                    citation_parts.append(metadata['document_type'])
                if metadata.get('document_number'):
                    citation_parts.append(f"Nomor {metadata['document_number']}")
                if metadata.get('pasal'):
                    citation_parts.append(metadata['pasal'])
                if metadata.get('ayat'):
                    citation_parts.append(f"Ayat {metadata['ayat']}")
                
                if citation_parts:
                    citation = " - ".join(citation_parts)
                    source_citations.append(citation)
                    source_details.append(f"- {citation}\n  {text}...")
            
            sources_text = "\n".join(source_details[:10])
            
            # LLM verification terhadap sumber hukum
            system_prompt = """Anda adalah Judge Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. VERIFIKASI apakah jawaban SELARAS dengan sumber hukum yang tersedia
2. CEK apakah ada HALUSINASI (informasi yang tidak ada di sumber)
3. PASTIKAN semua pernyataan faktual memiliki DASAR HUKUM yang jelas
4. BERIKAN score 0-100 berdasarkan validitas dan keselarasan dengan sumber
5. IDENTIFIKASI informasi yang KURANG atau TIDAK DITEMUKAN di sumber (jika ada)
6. TENTUKAN apakah perlu REVISI berdasarkan score dan issues
7. VALIDASI KONSISTENSI TABEL (CRITICAL): Jika jawaban mengutip tabel, pastikan:
   - Nomor tabel yang dikutip SESUAI dengan isi tabel dalam sumber
   - Nomor indikator yang disebutkan SESUAI dengan tabel yang dikutip
   - Aspek yang disebutkan SESUAI dengan tabel yang dikutip
   - Contoh: Jika pertanyaan tentang "Aspek kedua", jawaban harus mengutip Tabel 4, bukan Tabel 3
   - Contoh: Jika jawaban mengutip Tabel 4 untuk Aspek 2, indikator harus 11-14, bukan 1-5

Penting:
- Jawaban harus dapat ditelusuri kembali ke sumber hukum
- Tidak boleh ada informasi yang tidak ada di sumber
- Setiap pernyataan faktual harus memiliki sitasi yang valid
- Score tinggi jika jawaban selaras penuh dengan sumber
- Jika score < 70 atau ada halusinasi, tandai needs_revision = true
- Jika needs_revision = true, sebutkan topik/konsep yang perlu dicari lagi
- VALIDASI TABEL: Jika ada inkonsistensi tabel (misal: kutip Tabel 3 untuk Aspek 2), ini adalah HALUSINASI KRITIS dan harus ditandai"""

            user_prompt = f"""Pertanyaan User:
{query}

Jawaban yang Dihasilkan:
{answer}

Sumber Hukum yang Tersedia:
{sources_text}

Lakukan Verifikasi:
1. Apakah jawaban SELARAS dengan sumber hukum yang tersedia?
2. Apakah ada informasi dalam jawaban yang TIDAK ADA di sumber (halusinasi)?
3. Apakah semua pernyataan faktual memiliki dasar hukum yang jelas?
4. Informasi apa yang KURANG atau TIDAK DITEMUKAN di sumber yang seharusnya ada?
5. Berikan score 0-100 berdasarkan:
   - Keselarasan dengan sumber (40%)
   - Tidak ada halusinasi (30%)
   - Dasar hukum jelas (30%)
6. Tentukan apakah perlu REVISI:
   - needs_revision = true jika: score < 70 ATAU ada halusinasi ATAU banyak issues
   - Jika needs_revision = true, sebutkan topik/konsep yang perlu dicari lagi

Format output:
{{
    "is_valid": true/false,
    "score": 0-100,
    "needs_revision": true/false,
    "issues": ["list of issues jika ada"],
    "validated_citations": ["list of citations yang valid"],
    "hallucinations": ["list of halusinasi jika ada"],
    "missing_topics": ["list of topik/konsep yang perlu dicari lagi jika needs_revision = true"]
}}"""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = llm_service.generate_chat_completion(messages)
            judgment_text = response.get("content", "")
            
            # Parse judgment result
            is_valid = self._parse_is_valid(judgment_text)
            score = self._parse_score(judgment_text)
            issues = self._parse_issues(judgment_text)
            hallucinations = self._parse_hallucinations(judgment_text)
            missing_topics = self._parse_missing_topics(judgment_text)
            
            # CRITICAL: Check table consistency (for queries about aspects/indicators)
            table_check = self._check_table_consistency(answer, chunks, query)
            if not table_check["is_consistent"]:
                # Add table consistency issues to issues list
                issues.extend(table_check["issues"])
                # Add to hallucinations if table mismatch detected
                if table_check["issues"]:
                    hallucinations.extend([f"Table inconsistency: {issue}" for issue in table_check["issues"]])
                logger.warning(f"[Judge Agent] Table consistency check failed: {table_check['issues']}")
            
            # Decision logic: Determine if revision is needed
            needs_revision = self._decide_revision_needed(
                score=score,
                is_valid=is_valid,
                issues=issues,
                hallucinations=hallucinations
            )
            
            # Generate retrieval queries if revision is needed
            retrieval_queries = []
            if needs_revision:
                retrieval_queries = self._generate_retrieval_queries(
                    query=query,
                    answer=answer,
                    missing_topics=missing_topics,
                    issues=issues,
                    hallucinations=hallucinations
                )
            
            logger.info(f"[Judge Agent] Verifikasi complete: valid={is_valid}, score={score}/100, needs_revision={needs_revision}")
            
            if issues:
                logger.warning(f"[Judge Agent] Issues ditemukan: {issues}")
            if hallucinations:
                logger.error(f"[Judge Agent] Hallucinations detected: {hallucinations}")
            if needs_revision:
                logger.warning(f"[Judge Agent] ⚠️ REVISION NEEDED: Score {score} < threshold or issues found")
                logger.info(f"[Judge Agent] Retrieval queries generated: {retrieval_queries}")
            
            return {
                "is_valid": is_valid,
                "score": score,
                "judgment": judgment_text,
                "issues": issues,
                "hallucinations": hallucinations,
                "sources_checked": len(chunks),
                "source_citations": source_citations[:10],
                # NEW: Revision decision fields
                "needs_revision": needs_revision,
                "revision_reason": self._get_revision_reason(
                    score=score,
                    is_valid=is_valid,
                    issues=issues,
                    hallucinations=hallucinations
                ),
                "retrieval_queries": retrieval_queries,
                "missing_topics": missing_topics
            }
            
        except Exception as e:
            logger.error(f"[Judge Agent] Error: {e}")
            return {
                "is_valid": True,  # Default valid jika error
                "score": 50,
                "judgment": f"Error dalam judgment: {str(e)}",
                "issues": [],
                "hallucinations": [],
                "sources_checked": len(chunks),
                "source_citations": []
            }
    
    def _parse_is_valid(self, text: str) -> bool:
        """Parse is_valid dari judgment text"""
        text_lower = text.lower()
        # Check for explicit true/false
        if '"is_valid": true' in text_lower or '"is_valid":true' in text_lower:
            return True
        if '"is_valid": false' in text_lower or '"is_valid":false' in text_lower:
            return False
        # Fallback: check for keywords
        if "valid" in text_lower and ("true" in text_lower or "selaras" in text_lower):
            return True
        return False
    
    def _parse_score(self, text: str) -> int:
        """Parse score dari judgment text"""
        score_match = re.search(r'"score":\s*(\d+)', text)
        if score_match:
            return int(score_match.group(1))
        # Fallback: extract any number 0-100
        score_match = re.search(r'\b([0-9]|[1-9][0-9]|100)\b', text)
        if score_match:
            score = int(score_match.group(1))
            if 0 <= score <= 100:
                return score
        return 70  # Default score
    
    def _parse_issues(self, text: str) -> List[str]:
        """Parse issues dari judgment text"""
        issues = []
        # Try to extract from JSON-like format
        if '"issues":' in text:
            import json
            try:
                # Extract JSON part
                start = text.find('"issues":')
                if start != -1:
                    bracket_start = text.find('[', start)
                    bracket_end = text.find(']', bracket_start)
                    if bracket_start != -1 and bracket_end != -1:
                        issues_str = text[bracket_start:bracket_end+1]
                        issues_list = json.loads(issues_str)
                        if isinstance(issues_list, list):
                            return issues_list
            except:
                pass
        return issues
    
    def _parse_hallucinations(self, text: str) -> List[str]:
        """Parse hallucinations dari judgment text"""
        hallucinations = []
        if '"hallucinations":' in text:
            import json
            try:
                start = text.find('"hallucinations":')
                bracket_start = text.find('[', start)
                bracket_end = text.find(']', bracket_start)
                if bracket_start != -1 and bracket_end != -1:
                    hallucinations_str = text[bracket_start:bracket_end+1]
                    hallucinations_list = json.loads(hallucinations_str)
                    if isinstance(hallucinations_list, list):
                        return hallucinations_list
            except:
                pass
        return hallucinations
    
    def _parse_missing_topics(self, text: str) -> List[str]:
        """Parse missing_topics dari judgment text"""
        missing_topics = []
        if '"missing_topics":' in text:
            import json
            try:
                start = text.find('"missing_topics":')
                bracket_start = text.find('[', start)
                bracket_end = text.find(']', bracket_start)
                if bracket_start != -1 and bracket_end != -1:
                    topics_str = text[bracket_start:bracket_end+1]
                    topics_list = json.loads(topics_str)
                    if isinstance(topics_list, list):
                        return topics_list
            except:
                pass
        
        # Fallback: extract from text if JSON parsing fails
        if "missing_topics" in text.lower() or "topik" in text.lower():
            # Try to extract topics mentioned in text
            lines = text.split('\n')
            for line in lines:
                if any(keyword in line.lower() for keyword in ['topik', 'konsep', 'informasi', 'kurang']):
                    # Extract quoted strings or capitalized terms
                    quoted = re.findall(r'"([^"]+)"', line)
                    if quoted:
                        missing_topics.extend(quoted)
        
        return missing_topics[:5]  # Limit to 5 topics
    
    def _decide_revision_needed(
        self,
        score: int,
        is_valid: bool,
        issues: List[str],
        hallucinations: List[str]
    ) -> bool:
        """
        Decision logic: Determine if answer needs revision
        
        Revision is needed if:
        1. Score < MIN_SCORE_THRESHOLD, OR
        2. Answer is not valid, OR
        3. There are hallucinations, OR
        4. Too many issues (> 2)
        """
        if score < self.MIN_SCORE_THRESHOLD:
            return True
        if not is_valid:
            return True
        if len(hallucinations) > 0:
            return True
        if len(issues) > 2:
            return True
        
        return False
    
    def _get_revision_reason(
        self,
        score: int,
        is_valid: bool,
        issues: List[str],
        hallucinations: List[str]
    ) -> Dict[str, Any]:
        """Get reason for revision"""
        reasons = []
        
        if score < self.MIN_SCORE_THRESHOLD:
            reasons.append(f"low_score_{score}")
        if not is_valid:
            reasons.append("invalid_answer")
        if len(hallucinations) > 0:
            reasons.append(f"hallucinations_{len(hallucinations)}")
        if len(issues) > 2:
            reasons.append(f"too_many_issues_{len(issues)}")
        
        return {
            "reasons": reasons,
            "score": score,
            "is_valid": is_valid,
            "issues_count": len(issues),
            "hallucinations_count": len(hallucinations)
        }
    
    def _check_table_consistency(
        self,
        answer: str,
        chunks: List[Dict[str, Any]],
        query: str
    ) -> Dict[str, Any]:
        """
        Check if table citations in answer match actual table content in chunks
        
        Args:
            answer: Generated answer
            chunks: Source chunks
            query: Original query
            
        Returns:
            Dict with consistency check results
        """
        import re
        
        # Extract table mentions from answer
        table_mentions = re.findall(r'Tabel\s+(\d+)', answer, re.IGNORECASE)
        
        # Extract aspect mentions from query
        query_lower = query.lower()
        mentioned_aspect = None
        if "aspek kedua" in query_lower or "aspek 2" in query_lower:
            mentioned_aspect = 2
        elif "aspek pertama" in query_lower or "aspek 1" in query_lower:
            mentioned_aspect = 1
        elif "aspek ketiga" in query_lower or "aspek 3" in query_lower:
            mentioned_aspect = 3
        
        # Extract indicator mentions from answer
        indicator_mentions = re.findall(r'Indikator\s+(\d+)', answer, re.IGNORECASE)
        indicator_numbers = [int(ind) for ind in indicator_mentions if ind.isdigit()]
        
        # Check chunks for actual table numbers
        chunk_tables = set()
        chunk_aspects = set()
        chunk_indicators = set()
        
        for chunk in chunks:
            chunk_text = chunk.get('text', '')
            # Extract table numbers from chunk
            chunk_table_matches = re.findall(r'Tabel\s+(\d+)', chunk_text, re.IGNORECASE)
            chunk_tables.update([int(t) for t in chunk_table_matches if t.isdigit()])
            
            # Extract aspect mentions
            if "Aspek 1" in chunk_text or "Aspek pertama" in chunk_text:
                chunk_aspects.add(1)
            if "Aspek 2" in chunk_text or "Aspek kedua" in chunk_text:
                chunk_aspects.add(2)
            if "Aspek 3" in chunk_text or "Aspek ketiga" in chunk_text:
                chunk_aspects.add(3)
            
            # Extract indicators
            chunk_indicator_matches = re.findall(r'Indikator\s+(\d+)', chunk_text, re.IGNORECASE)
            chunk_indicators.update([int(ind) for ind in chunk_indicator_matches if ind.isdigit()])
        
        # Validation logic
        is_consistent = True
        issues = []
        
        # Check if table numbers in answer match chunks
        if table_mentions:
            answer_tables = set([int(t) for t in table_mentions if t.isdigit()])
            if chunk_tables and not answer_tables.intersection(chunk_tables):
                is_consistent = False
                issues.append(f"Tabel yang dikutip ({answer_tables}) tidak ditemukan dalam sumber ({chunk_tables})")
        
        # Check aspect-table consistency
        if mentioned_aspect:
            expected_table = 3 if mentioned_aspect == 1 else 4  # Aspek 1 = Tabel 3, Aspek 2/3 = Tabel 4
            if table_mentions:
                answer_tables = [int(t) for t in table_mentions if t.isdigit()]
                if expected_table not in answer_tables:
                    is_consistent = False
                    issues.append(f"Aspek {mentioned_aspect} seharusnya mengutip Tabel {expected_table}, bukan {answer_tables}")
        
        # Check indicator consistency
        if mentioned_aspect and indicator_numbers:
            expected_ranges = {
                1: (1, 6),    # Aspek 1 = Indikator 1-6
                2: (11, 14),  # Aspek 2 = Indikator 11-14
                3: (15, 18)   # Aspek 3 = Indikator 15-18
            }
            if mentioned_aspect in expected_ranges:
                min_ind, max_ind = expected_ranges[mentioned_aspect]
                wrong_indicators = [ind for ind in indicator_numbers if ind < min_ind or ind > max_ind]
                if wrong_indicators:
                    is_consistent = False
                    issues.append(f"Aspek {mentioned_aspect} seharusnya Indikator {min_ind}-{max_ind}, bukan {wrong_indicators}")
        
        return {
            "is_consistent": is_consistent,
            "issues": issues,
            "mentioned_tables": list(set([int(t) for t in table_mentions if t.isdigit()])),
            "chunk_tables": list(chunk_tables),
            "mentioned_aspect": mentioned_aspect,
            "mentioned_indicators": indicator_numbers,
            "chunk_indicators": list(chunk_indicators)
        }
    
    def _generate_retrieval_queries(
        self,
        query: str,
        answer: str,
        missing_topics: List[str],
        issues: List[str],
        hallucinations: List[str]
    ) -> List[str]:
        """
        Generate retrieval queries for additional retrieval
        
        Strategy:
        1. Use missing_topics if available
        2. Extract from hallucinations
        3. Extract from issues
        4. Fallback to original query with focus keywords
        """
        retrieval_queries = []
        
        # Strategy 1: Use missing_topics from LLM analysis
        if missing_topics:
            for topic in missing_topics[:3]:  # Max 3 topics
                # Create focused query combining original query context with missing topic
                focused_query = f"{query} {topic}"
                retrieval_queries.append(focused_query)
        
        # Strategy 2: Extract from hallucinations
        if hallucinations:
            for halluc in hallucinations[:2]:  # Max 2 hallucinations
                # Extract key terms from hallucination description
                # Remove common words and extract meaningful terms
                words = re.findall(r'\b[A-Z][a-z]+\b|\b[a-z]{4,}\b', halluc)
                if words:
                    key_terms = ' '.join(words[:3])
                    retrieval_queries.append(f"{query} {key_terms}")
        
        # Strategy 3: Extract from issues
        if issues and not retrieval_queries:
            # Extract legal references from issues (Pasal, Ayat, etc.)
            for issue in issues[:2]:
                # Look for legal references
                legal_refs = re.findall(r'(Pasal|pasal|Ayat|ayat|Perpres|PP|Permen|UU)\s+[\w\d]+', issue)
                if legal_refs:
                    retrieval_queries.append(f"{query} {' '.join(legal_refs)}")
        
        # Strategy 4: Fallback - enhance original query
        if not retrieval_queries:
            # Add focus keywords based on query type
            if "siapa" in query.lower() or "who" in query.lower():
                retrieval_queries.append(f"{query} kewenangan tanggung jawab")
            elif "bagaimana" in query.lower() or "how" in query.lower():
                retrieval_queries.append(f"{query} prosedur mekanisme")
            elif "kapan" in query.lower() or "when" in query.lower():
                retrieval_queries.append(f"{query} waktu deadline batas")
            else:
                retrieval_queries.append(query)
        
        # Remove duplicates and limit
        seen = set()
        unique_queries = []
        for q in retrieval_queries:
            q_normalized = q.lower().strip()
            if q_normalized not in seen and len(q) > 10:  # Min length
                seen.add(q_normalized)
                unique_queries.append(q)
        
        return unique_queries[:3]  # Max 3 queries

