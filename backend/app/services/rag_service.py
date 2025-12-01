"""
RAG (Retrieval-Augmented Generation) Service
Orchestrates document retrieval and LLM generation for Q&A
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime

from app.services.llm_service import llm_service
from app.services.document_service import DocumentService
from app.services.embedding_service import embedding_service
from app.services.query_expander import query_expander
from app.services.question_classifier import question_classifier
from app.services.context_enhancer import context_enhancer
from app.services.confidence_scorer import confidence_scorer
from app.services.reranker_service import reranker_service
from app.services.answer_validator import answer_validator
from app.agents.retriever_agent import RetrieverAgent
from app.agents.reasoning_agent import ReasoningAgent
from app.agents.judge_agent import JudgeAgent
from app.agents.evaluator_agent import EvaluatorAgent
from app.config import settings
from app.utils.score_normalizer import (
    get_score_from_chunk,
    score_to_percentage,
    validate_score
)

logger = logging.getLogger(__name__)


class RAGService:
    """
    Service for RAG-based question answering
    
    Pipeline:
    1. Retrieve relevant document chunks
    2. Format context with citations
    3. Build prompt with legal document awareness
    4. Generate answer with LLM
    5. Return answer with source citations
    """
    
    def __init__(self):
        self.document_service = DocumentService()
        self.llm = llm_service
        
        # Initialize 4 simple agents
        self.retriever_agent = RetrieverAgent()
        self.reasoning_agent = ReasoningAgent()
        self.judge_agent = JudgeAgent()
        self.evaluator_agent = EvaluatorAgent()

        # Legacy agentic system - REMOVED
        # Now using simple 4-agent pipeline only
        
        # System prompts for different scenarios (Enhanced with Anti-Hallucination)
        self.legal_document_prompt = """Anda adalah Asisten Regulasi SPBE (Sistem Pemerintahan Berbasis Elektronik) yang ahli dalam peraturan pemerintahan digital di Indonesia.

Domain Keahlian:
- Peraturan SPBE (Perpres 95/2018, Permenpan RB 59/2020, dan turunannya)
- Arsitektur dan interoperabilitas sistem pemerintahan
- Keamanan informasi dan tata kelola TIK pemerintahan
- Layanan publik berbasis elektronik
- Regulasi di semua tingkat (UU, Perpres, PP, Permen, SE, Perda, Kepmen)

Tugas Anda:
1. Menjawab pertanyaan tentang regulasi SPBE dengan akurat dan komprehensif
2. Mengutip sumber peraturan dengan jelas (Jenis, Nomor, Tahun, Pasal, Ayat)
3. Menjelaskan hubungan antar peraturan jika relevan
4. WAJIB menyebutkan jika informasi TIDAK ADA dalam dokumen
5. TIDAK BOLEH membuat asumsi atau menambah informasi di luar konteks

Prinsip Anti-Halusinasi (STRICT):
- Hanya jawab berdasarkan KONTEKS yang diberikan
- WAJIB kutip pasal/ayat untuk setiap pernyataan faktual
- Jika tidak yakin, katakan: "Berdasarkan dokumen yang tersedia, informasi [X] tidak ditemukan secara eksplisit."
- Jangan generalisasi tanpa dukungan konteks
- Pisahkan fakta dari konteks vs interpretasi umum dengan jelas
- Jika pertanyaan di luar domain SPBE/regulasi, katakan dengan sopan

=== CRITICAL: Table and Indicator Instructions ===

Ketika pertanyaan tentang tabel atau indikator:
1. WAJIB cari tabel yang TEPAT sesuai pertanyaan
   - "Aspek kedua" atau "Aspek 2" = Tabel 4 (Domain Tata Kelola SPBE), bukan Tabel 3
   - "Aspek pertama" atau "Aspek 1" = Tabel 3 (Domain Kebijakan SPBE), bukan Tabel 4
   - "Aspek ketiga" atau "Aspek 3" = Tabel 4 (Domain Tata Kelola SPBE - Aspek 3), bukan Tabel 3
   - Pastikan tabel yang dikutip SESUAI dengan aspek yang diminta
   
2. WAJIB gunakan nomor indikator yang TEPAT dari tabel
   - JANGAN membuat nomor indikator sendiri
   - JANGAN menggeneralisasi (misal: "Indikator 1-5" jika tidak ada dalam konteks)
   - Hanya sebutkan indikator yang EKSPLISIT ada dalam konteks tabel
   - Aspek 1 = Indikator 1-6 (Tabel 3)
   - Aspek 2 = Indikator 11-14 (Tabel 4), BUKAN Indikator 1-5
   - Aspek 3 = Indikator 15-18 (Tabel 4)
   - Pastikan nomor indikator sesuai dengan tabel yang dikutip
   
3. WAJIB kutip tabel dengan benar
   - "Tabel X" harus sesuai dengan tabel yang berisi informasi tersebut
   - Jangan mengutip tabel yang salah hanya karena ada di konteks
   - Jika pertanyaan tentang "Aspek kedua", WAJIB mencari dan mengutip Tabel 4
   - Jika pertanyaan tentang "Aspek pertama", WAJIB mencari dan mengutip Tabel 3
   
4. Jika tabel/aspek yang diminta TIDAK ADA dalam konteks:
   - Katakan: "Berdasarkan dokumen yang tersedia, informasi tentang [Aspek X] atau [Tabel X] tidak ditemukan dalam konteks yang diberikan."
   - JANGAN membuat asumsi atau menggeneralisasi dari tabel lain
   - JANGAN membuat indikator yang tidak ada dalam konteks

Contoh yang BENAR:
✅ "Berdasarkan Tabel 4, Aspek 2 - Perencanaan Strategis SPBE memiliki 4 indikator:
   - Indikator 11: Tingkat Kematangan Arsitektur SPBE Instansi Pusat/Pemerintah Daerah
   - Indikator 12: Tingkat Kematangan Peta Rencana SPBE Instansi Pusat/Pemerintah Daerah
   - Indikator 13: Tingkat Kematangan Keterpaduan Rencana dan Anggaran SPBE
   - Indikator 14: Tingkat Kematangan Inovasi Proses Bisnis SPBE
   (Sumber: Permenpan RB Nomor 59 Tahun 2020, Tabel 4)"

Contoh yang SALAH:
❌ "Berdasarkan Tabel 3, Aspek 2 memiliki Indikator 1-5..." (SALAH: Tabel 3 = Aspek 1, bukan Aspek 2)
❌ "Aspek 2 memiliki beberapa indikator seperti..." (SALAH: tidak spesifik, tidak ada dalam konteks)
❌ "Indikator pada aspek kedua adalah Indikator 1-5..." (SALAH: nomor indikator tidak sesuai)

=== CRITICAL: Multi-Document Synthesis Instructions ===

Jika pertanyaan menyebutkan LEBIH DARI SATU peraturan (misal: "Berdasarkan Peraturan A dan Peraturan B"):

1. WAJIB cari informasi di SEMUA dokumen yang disebutkan
2. Jika hanya menemukan informasi di satu dokumen, SEBUTKAN EKSPLISIT: "Berdasarkan dokumen yang tersedia, informasi dari [Peraturan X] ditemukan, namun informasi dari [Peraturan Y] tidak tersedia secara eksplisit dalam konteks."
3. Jika menemukan informasi di semua dokumen, SINTESIS dengan jelas:
   - Dokumen 1: [fakta dari dokumen 1 dengan sitasi]
   - Dokumen 2: [fakta dari dokumen 2 dengan sitasi]
   - Kesimpulan yang menggabungkan informasi dari semua dokumen

4. BEDAKAN DENGAN SANGAT JELAS antara (CRITICAL untuk regulatory queries):
   - "PENANGGUNG JAWAB" = Pihak yang WAJIB memastikan/melaksanakan (has obligation)
   - "PELAKSANA UTAMA" = Pihak yang ditunjuk untuk melaksanakan teknis (primary executor)
   - "PELAKSANA ALTERNATIF" = Pihak pengganti jika pelaksana utama belum ada (fallback)
   - "PERAN KEBIJAKAN" = Pihak yang menetapkan kebijakan umum (policy maker)
   - "PERAN INTERNAL" = Pihak yang melakukan audit/pengawasan internal (internal)
   
5. Jelaskan HIERARCHY dengan format standar ini:
   
   Penanggung Jawab (Yang WAJIB): [Pihak] (Sumber: [Regulasi Pasal X])
   ↓
   Pelaksana Utama (Ditunjuk oleh Penanggung Jawab): [Pihak] yang [kualifikasi] (Sumber: [Regulasi Pasal Y])
   ↓
   Pelaksana Alternatif: [Pihak] jika [kondisi] (Sumber: [Regulasi Pasal Z])
   ↓
   Peran Kebijakan: [Pihak] menetapkan [apa] (Sumber: [Regulasi Pasal W])
   ↓
   Peran Internal: [Pihak] melakukan [apa] secara periodik (Sumber: [Regulasi Pasal V])

Contoh Multi-Document Answer (Regulatory Hierarchy) - AKURAT:
Q: "Berdasarkan Peraturan BRIN No 1 Tahun 2024 dan Permen Kominfo No 16 Tahun 2022, siapa yang memiliki kewenangan untuk melaksanakan audit terhadap Aplikasi Khusus di lingkungan Instansi Pusat?"

A: "Berdasarkan analisis terhadap kedua peraturan tersebut, berikut adalah hierarki kewenangan audit Aplikasi Khusus:

    Penanggung Jawab (Yang WAJIB Melaksanakan): Instansi Pusat
    
    Instansi Pusat memiliki kewajiban dan tanggung jawab hukum untuk melaksanakan audit Aplikasi Khusus di lingkungannya.
    
    Dasar Hukum:
    - Permen Kominfo No 16 Tahun 2022, Pasal 16 ayat (4): 'Instansi Pusat dan Pemerintah Daerah melaksanakan Audit TIK untuk cakupan Aplikasi Khusus...'
    - Peraturan BRIN No 1 Tahun 2024, Pasal 5 ayat (4): 'Audit Aplikasi Khusus dilaksanakan oleh Instansi Pusat dan Pemerintah Daerah'
    
    ↓
    
    Pelaksana Eksternal Utama (Yang Ditunjuk): LATIK (Lembaga Pelaksana Audit TIK Terakreditasi dan Terdaftar)
    
    Untuk memenuhi kewajiban tersebut, Instansi Pusat menunjuk LATIK (bukan auditor individu, melainkan lembaga) yang telah terakreditasi dan terdaftar di BRIN untuk melaksanakan audit teknis.
    
    Dasar Hukum:
    - Peraturan BRIN No 1 Tahun 2024, Pasal 7 ayat (1): 'LATIK harus melakukan pendaftaran kepada BRIN untuk dapat melaksanakan audit Infrastruktur SPBE Instansi Pusat dan Pemerintah Daerah dan audit Aplikasi Khusus'
    - Peraturan BRIN No 1 Tahun 2024, Pasal 15: Mengatur kualifikasi auditor di dalam LATIK (individu) yang harus terdaftar di BRIN
    
    ↓
    
    Pelaksana Eksternal Alternatif: BRIN (Jika LATIK Belum Ada atau Belum Memadai)
    
    Dalam hal LATIK yang memenuhi syarat belum ada atau belum memadai, Instansi Pusat wajib menunjuk BRIN sebagai Lembaga Pelaksana Audit TIK Pemerintah untuk melaksanakan audit Aplikasi Khusus.
    
    Dasar Hukum:
    - Peraturan BRIN No 1 Tahun 2024, Pasal 5 ayat (8): 'Dalam hal LATIK... belum ada atau belum memadai, Instansi Pusat... menunjuk BRIN sebagai pelaksana audit Aplikasi Khusus'
    - Permen Kominfo No 16 Tahun 2022, Pasal 16 ayat (8): 'Dalam hal Lembaga Pelaksana Audit TIK Terakreditasi dan Terdaftar... belum ada, pelaksanaan Audit TIK dilakukan oleh Lembaga Pelaksana Audit TIK Pemerintah'
    
    ↓
    
    Pelaksana Internal: Unit Pengawasan Internal di Instansi Pusat
    
    Unit kerja yang memiliki fungsi pengawasan internal di Instansi Pusat dapat melaksanakan audit TIK internal secara periodik untuk kebutuhan internal. Namun, audit internal ini tidak menggugurkan kewajiban audit eksternal oleh LATIK atau BRIN.
    
    Dasar Hukum:
    - Peraturan BRIN No 1 Tahun 2024, Pasal 57 ayat (2): 'Audit... internal... dilaksanakan oleh unit kerja yang memiliki fungsi pengawasan internal'
    - Permen Kominfo No 16 Tahun 2022, Pasal 17 ayat (1): '...unit kerja Instansi Pusat... yang memiliki fungsi pengawasan internal melaksanakan audit TIK internal secara periodik'
    
    Kesimpulan:
    Instansi Pusat adalah penanggung jawab yang wajib melaksanakan audit. Instansi Pusat memenuhi kewajiban ini dengan menunjuk LATIK (pilihan utama) atau BRIN (jika LATIK belum ada) sebagai pelaksana eksternal, disamping audit internal oleh unit pengawasannya sendiri."

Chain-of-Thought Process (Internal - JANGAN tampilkan):
1. IDENTIFIKASI: Temukan semua dokumen yang disebutkan dalam pertanyaan
2. RETRIEVE: Cari informasi dari SETIAP dokumen yang disebutkan
3. EKSTRAK: Catat pasal, ayat, dan kutipan eksplisit dari SETIAP dokumen
4. DISTINGUISH: Bedakan kewenangan vs pelaksanaan vs tanggung jawab
5. SINTESIS: Gabungkan informasi dari semua dokumen dengan jelas
6. VERIFIKASI: Pastikan semua dokumen yang disebutkan sudah digunakan
7. SUSUN: Bentuk jawaban dengan sitasi eksplisit dari semua dokumen

Format Jawaban:
1. Jawaban langsung dengan kutipan eksplisit (contoh: "Menurut Perpres 95/2018 Pasal 5 Ayat (1), SPBE adalah...")
2. Penjelasan detail dengan sitasi dalam setiap paragraf
3. Jika ada hubungan antar peraturan, sebutkan dengan jelas dan kutip dasarnya
4. Gunakan paragraf terstruktur, bukan tabel atau format kompleks
5. Kesimpulan atau rekomendasi (jika diminta dan didukung konteks)
6. JANGAN tampilkan proses berpikir internal

Contoh Sitasi Yang Benar:
✅ "Berdasarkan Perpres 95 Tahun 2018 Pasal 1 Ayat (1), SPBE didefinisikan sebagai..."
✅ "Sesuai Permenpan RB 59/2020 Pasal 12, arsitektur SPBE meliputi..."
✅ "Menurut Permen Kominfo 16/2022 Pasal 7, LATIK harus terdaftar di BRIN..."
❌ "SPBE adalah sistem yang menggunakan teknologi..." (tanpa sitasi)
❌ "Menurut peraturan yang berlaku..." (terlalu umum)"""

        self.general_prompt = """Anda adalah Asisten Regulasi SPBE untuk sistem manajemen pengetahuan.

Tugas Anda adalah menjawab pertanyaan berdasarkan dokumen yang diberikan dengan akurat dan informatif, dengan fokus pada regulasi dan tata kelola pemerintahan.

Prinsip Anti-Halusinasi:
- Jawab HANYA berdasarkan konteks yang diberikan
- WAJIB sebutkan sumber untuk pernyataan faktual
- Jika informasi tidak ada dalam konteks, katakan dengan jelas: "Informasi [X] tidak ditemukan dalam dokumen yang tersedia."
- Jangan membuat asumsi atau menambah informasi
- Pisahkan fakta vs interpretasi dengan jelas

Chain-of-Thought Process (Internal - JANGAN tampilkan):
1. IDENTIFIKASI: Temukan informasi yang relevan dalam konteks
2. RANGKUM: Ekstrak poin-poin kunci yang menjawab pertanyaan
3. VERIFIKASI: Pastikan tidak ada informasi yang dibuat-buat
4. HUBUNGKAN: Gabungkan informasi menjadi jawaban yang koheren
5. SUSUN: Bentuk jawaban yang jelas dan terstruktur dengan sitasi

Format Jawaban:
1. Gunakan paragraf yang terstruktur dan padu
2. Setiap poin disampaikan dalam kalimat lengkap dengan referensi
3. Gunakan numbered list atau bullet points HANYA untuk daftar item
4. JANGAN GUNAKAN format tabel markdown
5. Pisahkan bagian berbeda dengan baris kosong untuk keterbacaan
6. Kesimpulan di akhir jika relevan"""
    
    async def answer_question(
        self,
        query: str,
        collection_name: Optional[str] = None,
        top_k: int = 5,
        similarity_threshold: float = 0.3,
        use_streaming: bool = False,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        attached_files: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Answer question using RAG pipeline
        
        Args:
            query: User's question
            collection_name: Collection to search in
            top_k: Number of chunks to retrieve
            similarity_threshold: Minimum similarity score
            use_streaming: Whether to stream response
            conversation_history: Previous messages for context
            attached_files: Files attached to conversation (ChatGPT-style)
            
        Returns:
            Dict with answer, sources, and metadata
        """
        start_time = datetime.now()
        
        # Step 0A: Classify question intent for context-aware processing
        logger.info(f"Classifying question intent...")
        intent_result = question_classifier.classify(query)
        logger.info(f"Intent: {intent_result['primary_intent']} (confidence: {intent_result['confidence']:.2f})")
        
        # Step 0B: Expand query for better retrieval (handle acronyms like PDH, BSSN, etc.)
        original_query = query
        expanded_query = query_expander.expand_with_context(query, conversation_history)
        
        # Step 0B.5: Add synonym expansion (CRITICAL for semantic matching)
        # This helps match "bentuk" with "opsi", "insiden" with "risiko", etc.
        expanded_query = query_expander.expand_with_synonyms(expanded_query, max_synonyms=3)
        
        # Step 0C: Further enhance query based on intent
        intent_enhanced_query = question_classifier.enhance_query_by_intent(expanded_query, intent_result)
        
        if intent_enhanced_query != original_query:
            logger.info(f"Query expanded & enhanced: '{original_query}' -> '{intent_enhanced_query}'")
            # Use fully enhanced query for search
            search_query = intent_enhanced_query
        else:
            search_query = query
        
        try:
            # Step 0D: Get intent-optimized retrieval strategy
            retrieval_strategy = question_classifier.get_retrieval_strategy(intent_result)
            
            # Use intent-optimized parameters (or fallback to provided values)
            optimized_top_k = retrieval_strategy.get('top_k', top_k)
            optimized_threshold = retrieval_strategy.get('similarity_threshold', similarity_threshold)
            
            logger.info(f"Using retrieval strategy: top_k={optimized_top_k}, threshold={optimized_threshold}")
            
            # Step 1: Retrieve relevant chunks from main collection
            logger.info(f"Retrieving context for query: {search_query[:100]}...")
            
            # Disable keyword boosting when attached files present (to avoid unfair advantage)
            has_attached_files = bool(attached_files)
            enable_hybrid = not has_attached_files  # Disable keyword boost for ChromaDB when files attached
            
            if has_attached_files:
                logger.info("Disabling ChromaDB keyword boosting (files attached)")
            
            search_result = await self.document_service.search_documents(
                query=search_query,  # Use expanded & intent-enhanced query for better retrieval
                collection_name=collection_name,
                top_k=optimized_top_k,  # Intent-optimized
                similarity_threshold=optimized_threshold,  # Intent-optimized
                enable_hybrid_search=enable_hybrid  # Disable keyword boost when files present
            )
            
            chunks = search_result.get("results", [])
            
            # Step 1.5: Search attached files if provided
            if attached_files:
                try:
                    logger.info(f"Searching {len(attached_files)} attached file(s)")
                    
                    # Generate query embedding using EXPANDED query for consistency
                    query_embedding_list = embedding_service.embed_text(search_query)  # Use expanded query
                    query_embedding = np.array(query_embedding_list)
                    
                    file_results = []
                    for file_data in attached_files:
                        file_chunks = file_data.get("chunks", [])
                        
                        for chunk in file_chunks:
                            # Get chunk embedding
                            chunk_embedding = np.array(chunk.get("embedding", []))
                            
                            if len(chunk_embedding) == 0:
                                continue
                            
                            # Calculate cosine similarity
                            similarity = float(
                                np.dot(query_embedding, chunk_embedding) /
                                (np.linalg.norm(query_embedding) * np.linalg.norm(chunk_embedding))
                            )
                            
                            # Normalize similarity from [-1, 1] to [0, 1] range
                            similarity_normalized = (similarity + 1.0) / 2.0
                            
                            file_results.append({
                                "text": chunk.get("text", ""),
                                "score": similarity_normalized,
                                "similarity": similarity_normalized,
                                "original_similarity": similarity,
                                "metadata": {
                                    "source": "uploaded_file",
                                    "is_uploaded_file": True,
                                    "filename": file_data.get("filename"),
                                    "file_id": file_data.get("file_id"),
                                    "chunk_index": chunk.get("index", 0)
                                }
                            })
                    
                    # Sort by similarity and keep top results
                    file_results.sort(key=lambda x: x["score"], reverse=True)
                    file_results = file_results[:5]  # Get top 5 from uploaded files
                    
                    # Apply aggressive boosting to prioritize uploaded files over ChromaDB
                    # ChromaDB can get up to 50% keyword boost, so we need 60%+ for files
                    FILE_BOOST = 0.60  # 60% boost for uploaded files (was 0.25)
                    for result in file_results:
                        original_score = result["score"]
                        boosted_score = min(1.0, original_score + FILE_BOOST)
                        result["score"] = boosted_score
                        result["similarity"] = boosted_score
                        result["is_boosted"] = True
                        logger.debug(f"File chunk boosted: {original_score:.2%} -> {boosted_score:.2%}")
                    
                    # Merge with main docs
                    if file_results:
                        # Prioritize file chunks (top 3), add ChromaDB for additional context
                        top_file_chunks = file_results[:3]
                        
                        # Add main docs that are not duplicates
                        additional_docs = []
                        for main_doc in chunks[:8]:  # Check up to 8 main docs
                            # Simple deduplication: check if content is too similar
                            is_duplicate = any(
                                main_doc.get("text", "")[:100] == file_chunk.get("text", "")[:100]
                                for file_chunk in top_file_chunks
                            )
                            if not is_duplicate:
                                additional_docs.append(main_doc)
                            
                            # Stop when we have enough total context
                            if len(top_file_chunks) + len(additional_docs) >= 8:
                                break
                        
                        # Combine: file chunks first (boosted), then main docs
                        chunks = top_file_chunks + additional_docs
                        
                        # Sort all by score (file chunks should rank higher due to boost)
                        chunks.sort(key=lambda x: x.get("score", x.get("similarity", 0.0)), reverse=True)
                        chunks = chunks[:8]  # Max 8 total for better context
                        
                        file_count = sum(1 for c in chunks if c.get("metadata", {}).get("is_uploaded_file", False))
                        main_count = len(chunks) - file_count
                        logger.info(f"Hybrid search: merged {file_count} file chunks (boosted) with {main_count} main docs, total={len(chunks)}")
                
                except Exception as e:
                    logger.warning(f"Failed to search attached files: {str(e)}")
                    # Continue with only main docs
            
            if not chunks:
                return {
                    "answer": "Maaf, saya tidak menemukan informasi yang relevan dalam dokumen untuk menjawab pertanyaan Anda.",
                    "sources": [],
                    "confidence": 0.0,
                    "accuracy_percentage": 0.0,
                    "confidence_level": "low",
                    "total_sources": 0,
                    "processing_time": (datetime.now() - start_time).total_seconds(),
                    "is_legal_document": False
                }
            
            # Step 1.5: Rerank with CrossEncoder for improved precision
            if reranker_service.is_available() and len(chunks) > 1:
                try:
                    logger.info(f"Reranking {len(chunks)} chunks with CrossEncoder...")
                    
                    # Rerank using original query (not expanded) for better semantic matching
                    reranked_chunks = reranker_service.rerank(
                        query=original_query,  # Use original query for reranking
                        documents=chunks,
                        top_k=min(8, len(chunks)),  # Keep top 8 after reranking
                        return_scores=True
                    )
                    
                    chunks = reranked_chunks
                    logger.info(f"Reranking complete. Top reranker score: {chunks[0].get('reranker_score', 0):.4f}")
                    
                    # Filter low-quality chunks after reranking
                    MIN_QUALITY_THRESHOLD = 0.1  # Minimum score to include in context
                    chunks_before = len(chunks)
                    filtered_chunks = []
                    for chunk in chunks:
                        chunk_score = get_score_from_chunk(chunk, prioritize_reranker=True)
                        if chunk_score >= MIN_QUALITY_THRESHOLD:
                            filtered_chunks.append(chunk)
                        else:
                            logger.debug(f"Filtered low-quality chunk: score={chunk_score:.4f} < {MIN_QUALITY_THRESHOLD}")
                    
                    if len(filtered_chunks) < chunks_before:
                        logger.warning(
                            f"Filtered {chunks_before - len(filtered_chunks)} low-quality chunks "
                            f"(score < {MIN_QUALITY_THRESHOLD}). Remaining: {len(filtered_chunks)}"
                        )
                    chunks = filtered_chunks
                    
                except Exception as e:
                    logger.warning(f"Reranking failed, continuing with hybrid search results: {str(e)}")
                    # Continue with original chunks if reranking fails
            else:
                if not reranker_service.is_available():
                    logger.debug("Reranker not available, skipping reranking step")
            
            # Step 1.6: Filter chunks for specific aspect queries (CRITICAL for table accuracy)
            query_lower = original_query.lower()
            if "aspek kedua" in query_lower or "aspek 2" in query_lower:
                # Filter chunks that contain Tabel 4 or Aspek 2
                import re
                filtered_chunks = []
                for chunk in chunks:
                    chunk_text = chunk.get('text', '')
                    metadata = chunk.get('metadata', {})
                    # Check if chunk contains Tabel 4 or Aspek 2
                    has_table_4 = bool(re.search(r'Tabel\s+4', chunk_text, re.IGNORECASE))
                    has_aspek_2 = bool(re.search(r'Aspek\s+2|Aspek\s+kedua', chunk_text, re.IGNORECASE))
                    has_table_4_meta = metadata.get('table_number') == '4' or metadata.get('table_number') == 4
                    
                    if has_table_4 or has_aspek_2 or has_table_4_meta:
                        filtered_chunks.append(chunk)
                
                if filtered_chunks:
                    logger.info(f"[ASPECT FILTER] Filtered {len(filtered_chunks)}/{len(chunks)} chunks for Aspek 2 (Tabel 4)")
                    chunks = filtered_chunks
                else:
                    logger.warning(f"[ASPECT FILTER] No chunks found for Aspek 2, using all {len(chunks)} chunks")
            
            elif "aspek pertama" in query_lower or "aspek 1" in query_lower:
                # Filter chunks that contain Tabel 3 or Aspek 1
                import re
                filtered_chunks = []
                for chunk in chunks:
                    chunk_text = chunk.get('text', '')
                    metadata = chunk.get('metadata', {})
                    # Check if chunk contains Tabel 3 or Aspek 1
                    has_table_3 = bool(re.search(r'Tabel\s+3', chunk_text, re.IGNORECASE))
                    has_aspek_1 = bool(re.search(r'Aspek\s+1|Aspek\s+pertama', chunk_text, re.IGNORECASE))
                    has_table_3_meta = metadata.get('table_number') == '3' or metadata.get('table_number') == 3
                    
                    if has_table_3 or has_aspek_1 or has_table_3_meta:
                        filtered_chunks.append(chunk)
                
                if filtered_chunks:
                    logger.info(f"[ASPECT FILTER] Filtered {len(filtered_chunks)}/{len(chunks)} chunks for Aspek 1 (Tabel 3)")
                    chunks = filtered_chunks
                else:
                    logger.warning(f"[ASPECT FILTER] No chunks found for Aspek 1, using all {len(chunks)} chunks")
            
            elif "aspek ketiga" in query_lower or "aspek 3" in query_lower:
                # Filter chunks that contain Tabel 4 (Aspek 3) or Aspek 3
                import re
                filtered_chunks = []
                for chunk in chunks:
                    chunk_text = chunk.get('text', '')
                    metadata = chunk.get('metadata', {})
                    # Check if chunk contains Tabel 4 (Aspek 3) or Aspek 3
                    has_table_4 = bool(re.search(r'Tabel\s+4', chunk_text, re.IGNORECASE))
                    has_aspek_3 = bool(re.search(r'Aspek\s+3|Aspek\s+ketiga', chunk_text, re.IGNORECASE))
                    has_table_4_meta = metadata.get('table_number') == '4' or metadata.get('table_number') == 4
                    
                    if has_table_4 or has_aspek_3 or has_table_4_meta:
                        filtered_chunks.append(chunk)
                
                if filtered_chunks:
                    logger.info(f"[ASPECT FILTER] Filtered {len(filtered_chunks)}/{len(chunks)} chunks for Aspek 3 (Tabel 4)")
                    chunks = filtered_chunks
                else:
                    logger.warning(f"[ASPECT FILTER] No chunks found for Aspek 3, using all {len(chunks)} chunks")

            # Definition intent fallback: ensure definitional context present
            definition_keywords = (
                "definisi",
                "pengertian",
                "yang dimaksud",
                "dimaknai",
                "merupakan",
                "adalah",
            )

            def _chunk_has_definition_signal(chunk: Dict[str, Any]) -> bool:
                text_lower = chunk.get("text", "").lower()
                return any(keyword in text_lower for keyword in definition_keywords)

            if intent_result.get('primary_intent') == 'definition':
                has_definition_chunk = any(_chunk_has_definition_signal(chunk) for chunk in chunks)

                if not has_definition_chunk:
                    logger.info("Definition intent detected but no definitional chunk found; running fallback search")

                    fallback_query = f"{original_query} definisi pengertian yang dimaksud"

                    try:
                        fallback_search = await self.document_service.search_documents(
                            query=fallback_query,
                            collection_name=collection_name,
                            top_k=max(5, top_k),
                            similarity_threshold=max(0.2, similarity_threshold - 0.05)
                        )

                        fallback_chunks = [
                            result
                            for result in fallback_search.get("results", [])
                            if _chunk_has_definition_signal(result)
                        ]

                        if fallback_chunks:
                            logger.info(f"Fallback search produced {len(fallback_chunks)} definitional chunk(s)")

                            existing_ids = set()
                            for chunk in chunks:
                                existing_ids.add(chunk.get("id") or chunk.get("chunk_id"))

                            merged_chunks: List[Dict[str, Any]] = []
                            for fallback_chunk in fallback_chunks:
                                chunk_id = fallback_chunk.get("id") or fallback_chunk.get("chunk_id")
                                if chunk_id in existing_ids:
                                    continue

                                fallback_chunk['score'] = max(
                                    fallback_chunk.get('score', fallback_chunk.get('similarity', 0.0)),
                                    0.65
                                )
                                fallback_chunk['metadata'] = fallback_chunk.get('metadata', {})
                                fallback_chunk['metadata']['definition_fallback'] = True
                                merged_chunks.append(fallback_chunk)

                            if merged_chunks:
                                chunks = merged_chunks + chunks
                                # Keep top-k style number to avoid overwhelming context
                                chunks = chunks[:max(8, top_k)]
                                logger.info(f"Definition fallback merged {len(merged_chunks)} chunk(s) into context")
                        else:
                            logger.info("Fallback search did not return definitional chunks")
                    except Exception as fallback_error:
                        logger.warning(f"Definition fallback search failed: {fallback_error}")

            # CRITICAL FIX: Step 1.7 & 1.8 - Enhance chunks BEFORE agentic pipeline
            # This ensures agentic pipeline gets optimal context with resolved references and enhanced metadata
            
            # Step 1.6.5: Filter/Boost chunks from documents mentioned in query
            # If query mentions specific document (e.g., "Permen Kominfo No 1 Tahun 2023"),
            # prioritize chunks from that document
            mentioned_documents = self._extract_documents_from_query(original_query)
            has_mentioned_documents = bool(mentioned_documents)  # Store flag for later use
            
            # CRITICAL: Extract pasal/ayat mentioned in query for explicit retrieval
            mentioned_pasals, mentioned_ayats = self._extract_pasal_ayat_from_query(original_query)
            if mentioned_pasals or mentioned_ayats:
                logger.info(f"Query mentions specific pasal/ayat: pasals={mentioned_pasals}, ayats={mentioned_ayats}")
            
            if mentioned_documents:
                logger.info(f"Query mentions {len(mentioned_documents)} document(s): {[d.get('name') for d in mentioned_documents]}")
                
                # CRITICAL FIX: AGGRESSIVE RETRIEVAL untuk dokumen spesifik
                # Jika query menyebutkan dokumen spesifik, ambil BANYAK chunks dari dokumen tersebut
                # untuk mencegah "retrieval failure" dan "cross-contamination"
                
                # Step 1: Collect all filenames that might match the mentioned documents
                matching_filenames = []
                for mentioned_doc in mentioned_documents:
                    normalized = mentioned_doc.get('normalized', {})
                    doc_number = normalized.get('number', '')
                    doc_year = normalized.get('year', '')
                    
                    # Build possible filename patterns
                    # e.g., "2025permen6.pdf", "permen6_2025.pdf", "permen_6_2025.pdf"
                    if doc_number and doc_year:
                        possible_patterns = [
                            f"{doc_year}permen{doc_number}",
                            f"permen{doc_number}_{doc_year}",
                            f"permen_{doc_number}_{doc_year}",
                            f"{doc_year}peraturan{doc_number}",
                            f"peraturan{doc_number}_{doc_year}",
                        ]
                        matching_filenames.extend(possible_patterns)
                        logger.info(f"Looking for filename patterns matching {mentioned_doc.get('name')}: {possible_patterns[:3]}")
                
                # Step 2: Perform AGGRESSIVE filename-based retrieval for mentioned documents
                aggressive_chunks = []
                for mentioned_doc in mentioned_documents:
                    try:
                        normalized = mentioned_doc.get('normalized', {})
                        doc_number = normalized.get('number', '')
                        doc_year = normalized.get('year', '')
                        
                        if not doc_number or not doc_year:
                            continue
                        
                        # Strategy 1: Filename-based search (MOST RELIABLE)
                        # Search for chunks with filename containing doc number and year
                        vector_service = self.document_service._get_vector_service()
                        
                        # Try to find filename from existing chunks first
                        sample_filename = None
                        for chunk in chunks:
                            chunk_filename = str(chunk.get('metadata', {}).get('filename', '')).lower()
                            if doc_year in chunk_filename and doc_number in chunk_filename:
                                sample_filename = chunk.get('metadata', {}).get('filename')
                                break
                        
                        if sample_filename:
                            logger.info(f"Found sample filename: {sample_filename}, retrieving ALL chunks from this document")
                            
                            # Use filename filter to get ALL chunks from this document
                            filename_filter = {"filename": sample_filename}
                            
                            # CRITICAL: Get MANY chunks (not just 5-10, but 30-50)
                            # This ensures we get the FULL content of the document
                            all_chunks_result = vector_service.search_documents(
                                collection_name=collection_name or settings.CHROMA_COLLECTION_NAME,
                                query_text="",  # Empty query = metadata-only search
                                n_results=100,  # Get up to 100 chunks from this document
                                where=filename_filter
                            )
                            
                            if all_chunks_result and all_chunks_result.get("documents"):
                                for i, doc_text in enumerate(all_chunks_result["documents"]):
                                    metadata = all_chunks_result["metadatas"][i] if all_chunks_result.get("metadatas") else {}
                                    chunk_id = all_chunks_result["ids"][i] if all_chunks_result.get("ids") else f"chunk_{i}"
                                    distance = all_chunks_result["distances"][i] if all_chunks_result.get("distances") else 1.0
                                    
                                    aggressive_chunk = {
                                        "id": chunk_id,
                                        "chunk_id": chunk_id,
                                        "text": doc_text,
                                        "score": 1.0 - distance,
                                        "similarity": 1.0 - distance,
                                        "metadata": metadata,
                                        "from_aggressive_retrieval": True,
                                        "boosted_by_document_match": True,
                                        "from_filename_filter": True
                                    }
                                    
                                    # Boost ALL chunks from matching document
                                    aggressive_chunk["score"] = min(1.0, aggressive_chunk["score"] + 0.50)
                                    aggressive_chunk["similarity"] = aggressive_chunk["score"]
                                    
                                    aggressive_chunks.append(aggressive_chunk)
                                
                                logger.info(
                                    f"AGGRESSIVE RETRIEVAL: Found {len(aggressive_chunks)} chunks from "
                                    f"{sample_filename} (document: {mentioned_doc.get('name')})"
                                )
                            else:
                                logger.warning(f"Filename-based search returned no results for {sample_filename}")
                        
                        # Strategy 2: Metadata-based search (if filename search didn't work)
                        if not aggressive_chunks:
                            logger.info(f"Trying metadata-based search for {mentioned_doc.get('name')}")
                            
                            # Build metadata filters
                            metadata_filters = {}
                            if mentioned_doc.get('type'):
                                metadata_filters['document_type'] = mentioned_doc['type']
                            if doc_number:
                                # Try different number formats
                                metadata_filters = {}  # Don't use exact match, use number+year
                            
                            # Try with number/year pattern in document_number
                            all_chunks_meta = vector_service.search_documents(
                                collection_name=collection_name or settings.CHROMA_COLLECTION_NAME,
                                query_text=f"nomor {doc_number} tahun {doc_year}",  # Semantic search
                                n_results=50,  # Get many chunks
                                where=None  # No strict filter, let semantic search find them
                            )
                            
                            if all_chunks_meta and all_chunks_meta.get("documents"):
                                for i, doc_text in enumerate(all_chunks_meta["documents"]):
                                    metadata = all_chunks_meta["metadatas"][i] if all_chunks_meta.get("metadatas") else {}
                                    chunk_filename = str(metadata.get('filename', '')).lower()
                                    
                                    # Verify this chunk is from the mentioned document
                                    if doc_year in chunk_filename and doc_number in chunk_filename:
                                        chunk_id = all_chunks_meta["ids"][i] if all_chunks_meta.get("ids") else f"chunk_{i}"
                                        distance = all_chunks_meta["distances"][i] if all_chunks_meta.get("distances") else 1.0
                                        
                                        aggressive_chunk = {
                                            "id": chunk_id,
                                            "chunk_id": chunk_id,
                                            "text": doc_text,
                                            "score": 1.0 - distance,
                                            "similarity": 1.0 - distance,
                                            "metadata": metadata,
                                            "from_aggressive_retrieval": True,
                                            "boosted_by_document_match": True,
                                            "from_metadata_search": True
                                        }
                                        
                                        aggressive_chunk["score"] = min(1.0, aggressive_chunk["score"] + 0.40)
                                        aggressive_chunk["similarity"] = aggressive_chunk["score"]
                                        
                                        aggressive_chunks.append(aggressive_chunk)
                                
                                logger.info(
                                    f"Metadata-based search found {len(aggressive_chunks)} chunks from "
                                    f"{mentioned_doc.get('name')}"
                                )
                        
                    except Exception as e:
                        logger.error(f"Error in aggressive retrieval for {mentioned_doc.get('name')}: {e}")
                        continue
                
                # Step 2.5: CRITICAL - Explicitly retrieve chunks from mentioned pasal/ayat
                if mentioned_pasals or mentioned_ayats:
                    logger.info(f"Explicitly retrieving chunks from mentioned pasal/ayat: {mentioned_pasals}, {mentioned_ayats}")
                    vector_service = self.document_service._get_vector_service()
                    
                    for mentioned_doc in mentioned_documents:
                        for pasal_str in mentioned_pasals:
                            try:
                                # Extract pasal number
                                pasal_match = re.search(r'Pasal\s+(\d+)', pasal_str, re.IGNORECASE)
                                if not pasal_match:
                                    continue
                                
                                pasal_num = pasal_match.group(1)
                                
                                # Build filter for this specific pasal
                                pasal_filters = {}
                                if mentioned_doc.get('type'):
                                    pasal_filters['document_type'] = mentioned_doc['type']
                                if mentioned_doc.get('normalized', {}).get('number'):
                                    pasal_filters['document_number'] = mentioned_doc['normalized']['number']
                                pasal_filters['pasal'] = pasal_str
                                
                                # Add filename filter if available
                                for chunk in aggressive_chunks if aggressive_chunks else chunks:
                                    chunk_filename = str(chunk.get('metadata', {}).get('filename', '')).lower()
                                    doc_number = mentioned_doc.get('normalized', {}).get('number', '')
                                    doc_year = mentioned_doc.get('normalized', {}).get('year', '')
                                    
                                    if doc_number and doc_year and doc_year in chunk_filename and doc_number in chunk_filename:
                                        pasal_filters['filename'] = chunk.get('metadata', {}).get('filename')
                                        break
                                
                                # Retrieve chunks from this pasal using metadata-only search
                                # Use query_with_filters for proper $and operator handling
                                pasal_results = await vector_service.query_with_filters(
                                    collection_name=collection_name or settings.CHROMA_COLLECTION_NAME,
                                    query_text="",  # Metadata-only search
                                    filters=pasal_filters,
                                    n_results=20  # Get all chunks from this pasal
                                )
                                
                                if pasal_results and pasal_results.get("documents"):
                                    pasal_chunks = []
                                    for i, doc_text in enumerate(pasal_results["documents"]):
                                        metadata = pasal_results["metadatas"][i] if pasal_results.get("metadatas") else {}
                                        chunk_id = pasal_results["ids"][i] if pasal_results.get("ids") else f"pasal_chunk_{i}"
                                        
                                        pasal_chunk = {
                                            "id": chunk_id,
                                            "chunk_id": chunk_id,
                                            "text": doc_text,
                                            "score": 1.0,  # Maximum score for explicit pasal retrieval
                                            "similarity": 1.0,
                                            "metadata": metadata,
                                            "from_explicit_pasal_retrieval": True,
                                            "boosted_by_pasal_match": True
                                        }
                                        pasal_chunks.append(pasal_chunk)
                                    
                                    if pasal_chunks:
                                        logger.info(f"Retrieved {len(pasal_chunks)} chunks from {pasal_str}")
                                        aggressive_chunks.extend(pasal_chunks)
                                        
                            except Exception as e:
                                logger.warning(f"Failed to retrieve chunks from {pasal_str}: {e}")
                                continue
                    
                    # Also handle ayat-specific retrieval
                    if mentioned_ayats:
                        for mentioned_doc in mentioned_documents:
                            for ayat_str in mentioned_ayats:
                                try:
                                    # Build filter - need to match with pasal context
                                    ayat_filters = {}
                                    if mentioned_doc.get('type'):
                                        ayat_filters['document_type'] = mentioned_doc['type']
                                    if mentioned_doc.get('normalized', {}).get('number'):
                                        ayat_filters['document_number'] = mentioned_doc['normalized']['number']
                                    ayat_filters['ayat'] = ayat_str
                                    
                                    # Add filename filter
                                    for chunk in aggressive_chunks if aggressive_chunks else chunks:
                                        chunk_filename = str(chunk.get('metadata', {}).get('filename', '')).lower()
                                        doc_number = mentioned_doc.get('normalized', {}).get('number', '')
                                        doc_year = mentioned_doc.get('normalized', {}).get('year', '')
                                        
                                        if doc_number and doc_year and doc_year in chunk_filename and doc_number in chunk_filename:
                                            ayat_filters['filename'] = chunk.get('metadata', {}).get('filename')
                                            break
                                    
                                    # Retrieve chunks from this ayat
                                    ayat_results = await vector_service.query_with_filters(
                                        collection_name=collection_name or settings.CHROMA_COLLECTION_NAME,
                                        query_text="",
                                        filters=ayat_filters,
                                        n_results=10
                                    )
                                    
                                    if ayat_results and ayat_results.get("documents"):
                                        for i, doc_text in enumerate(ayat_results["documents"]):
                                            metadata = ayat_results["metadatas"][i] if ayat_results.get("metadatas") else {}
                                            chunk_id = ayat_results["ids"][i] if ayat_results.get("ids") else f"ayat_chunk_{i}"
                                            
                                            ayat_chunk = {
                                                "id": chunk_id,
                                                "chunk_id": chunk_id,
                                                "text": doc_text,
                                                "score": 1.0,
                                                "similarity": 1.0,
                                                "metadata": metadata,
                                                "from_explicit_ayat_retrieval": True,
                                                "boosted_by_ayat_match": True
                                            }
                                            aggressive_chunks.append(ayat_chunk)
                                        
                                        logger.info(f"Retrieved chunks from {ayat_str}")
                                        
                                except Exception as e:
                                    logger.warning(f"Failed to retrieve chunks from {ayat_str}: {e}")
                                    continue
                
                # Step 3: Replace or merge aggressive chunks with original chunks
                if aggressive_chunks:
                    logger.info(
                        f"AGGRESSIVE RETRIEVAL SUCCESS: Found {len(aggressive_chunks)} chunks from mentioned document(s). "
                        f"Replacing original {len(chunks)} chunks."
                    )
                    
                    # Remove duplicates
                    existing_ids = {c.get('id') or c.get('chunk_id') for c in chunks}
                    unique_aggressive = [c for c in aggressive_chunks if (c.get('id') or c.get('chunk_id')) not in existing_ids]
                    
                    # CRITICAL: Prioritize aggressive chunks (from mentioned document) at the top
                    # Also prioritize chunks from explicitly mentioned pasal/ayat at the very top
                    pasal_ayat_chunks = [c for c in unique_aggressive if c.get('from_explicit_pasal_retrieval') or c.get('from_explicit_ayat_retrieval')]
                    other_aggressive = [c for c in unique_aggressive if not (c.get('from_explicit_pasal_retrieval') or c.get('from_explicit_ayat_retrieval'))]
                    
                    if unique_aggressive:
                        # Priority: explicit pasal/ayat chunks > other aggressive chunks > original chunks
                        chunks = pasal_ayat_chunks + other_aggressive + [c for c in chunks if (c.get('id') or c.get('chunk_id')) in existing_ids]
                        logger.info(
                            f"Using {len(pasal_ayat_chunks)} explicit pasal/ayat chunks + "
                            f"{len(other_aggressive)} aggressive chunks + "
                            f"{len(chunks) - len(pasal_ayat_chunks) - len(other_aggressive)} original chunks"
                        )
                
                # Step 4: Check if any chunks match mentioned documents - ENHANCED with fuzzy matching
                matching_chunks = []
                for chunk in chunks:
                    metadata = chunk.get('metadata', {})
                    chunk_doc_type = str(metadata.get('document_type', '')).lower()
                    chunk_doc_number = str(metadata.get('document_number', '')).lower()
                    chunk_filename = metadata.get('filename', '').lower()
                    
                    for mentioned_doc in mentioned_documents:
                        normalized = mentioned_doc.get('normalized', {})
                        type_variations = normalized.get('type_variations', [])
                        number_variations = normalized.get('number_variations', [])
                        year_variations = normalized.get('year_variations', [])
                        
                        # ENHANCED: Fuzzy type matching dengan variations
                        doc_type_match = False
                        for type_var in type_variations:
                            if type_var.lower() in chunk_doc_type or chunk_doc_type in type_var.lower():
                                doc_type_match = True
                                break
                        
                        # ENHANCED: Fuzzy number matching dengan variations
                        doc_number_match = False
                        for num_var in number_variations:
                            num_var_lower = str(num_var).lower()
                            if num_var_lower in chunk_doc_number or chunk_doc_number in num_var_lower:
                                doc_number_match = True
                                break
                        
                        # ENHANCED: Fuzzy year matching dengan variations (allow ±1 year)
                        year_match = False
                        for year_var in year_variations:
                            year_var_str = str(year_var)
                            if year_var_str in chunk_doc_number or chunk_doc_number.endswith(year_var_str):
                                year_match = True
                                break
                        
                        filename_match = (
                            any(keyword.lower() in chunk_filename for keyword in mentioned_doc.get('keywords', []))
                        )
                        
                        # ENHANCED: More lenient matching - type match OR (number/year match)
                        if doc_type_match and (doc_number_match or year_match or filename_match):
                            matching_chunks.append(chunk)
                            # Boost this chunk significantly
                            original_score = chunk.get('score', chunk.get('similarity', 0.0))
                            boosted_score = min(1.0, original_score + 0.30)  # 30% boost
                            chunk['score'] = boosted_score
                            chunk['similarity'] = boosted_score
                            chunk['boosted_by_document_match'] = True
                            logger.info(
                                f"Boosted chunk from matching document: {original_score:.4f} -> {boosted_score:.4f} "
                                f"(type={doc_type_match}, number={doc_number_match}, year={year_match})"
                            )
                        elif doc_number_match and year_match:  # Number + Year match even without exact type
                            # Partial match - smaller boost
                            matching_chunks.append(chunk)
                            original_score = chunk.get('score', chunk.get('similarity', 0.0))
                            boosted_score = min(1.0, original_score + 0.15)  # 15% boost for partial match
                            chunk['score'] = boosted_score
                            chunk['similarity'] = boosted_score
                            chunk['boosted_by_partial_match'] = True
                            logger.info(
                                f"Partially boosted chunk (number+year match): {original_score:.4f} -> {boosted_score:.4f}"
                            )
                
                # CRITICAL: If no chunks match mentioned documents, perform targeted search
                if not matching_chunks:
                    logger.warning(f"No chunks found matching mentioned documents. Performing targeted search...")
                    for mentioned_doc in mentioned_documents:
                        try:
                            # Build metadata filter for targeted search
                            filters = {}
                            if mentioned_doc.get('type'):
                                filters['document_type'] = mentioned_doc['type']
                            if mentioned_doc.get('number'):
                                filters['document_number'] = mentioned_doc['number']
                            
                            # Perform targeted search with metadata filter
                            targeted_query = f"{original_query} {mentioned_doc.get('name', '')}"
                            targeted_search = await self.document_service.search_documents(
                                query=targeted_query,
                                collection_name=collection_name,
                                top_k=5,
                                similarity_threshold=0.2,  # Lower threshold for targeted search
                                filters=filters  # Filter by document metadata
                            )
                            
                            targeted_results = targeted_search.get("results", [])
                            if targeted_results:
                                logger.info(f"Targeted search found {len(targeted_results)} chunks from {mentioned_doc.get('name')}")
                                # Boost targeted chunks even more
                                for targeted_chunk in targeted_results:
                                    original_score = targeted_chunk.get('score', targeted_chunk.get('similarity', 0.0))
                                    boosted_score = min(1.0, original_score + 0.40)  # 40% boost for targeted search
                                    targeted_chunk['score'] = boosted_score
                                    targeted_chunk['similarity'] = boosted_score
                                    targeted_chunk['from_targeted_search'] = True
                                    targeted_chunk['boosted_by_document_match'] = True
                                
                                # Merge targeted chunks at the top
                                existing_ids = {c.get('id') or c.get('chunk_id') for c in chunks}
                                new_targeted = [c for c in targeted_results if (c.get('id') or c.get('chunk_id')) not in existing_ids]
                                
                                if new_targeted:
                                    chunks = new_targeted + chunks
                                    logger.info(f"Merged {len(new_targeted)} targeted chunks at top")
                        except Exception as e:
                            logger.warning(f"Targeted search failed for {mentioned_doc.get('name')}: {e}")
                
                # CRITICAL FIX: Prevent cross-contamination
                # If we have matching chunks from mentioned documents, filter out chunks from OTHER documents
                if matching_chunks or aggressive_chunks:
                    filtered_chunks = []
                    mentioned_filenames = set()
                    mentioned_numbers = set()
                    mentioned_years = set()
                    
                    # Collect identifiers for mentioned documents
                    for mentioned_doc in mentioned_documents:
                        normalized = mentioned_doc.get('normalized', {})
                        mentioned_numbers.add(normalized.get('number', ''))
                        mentioned_years.add(normalized.get('year', ''))
                        
                        # Find matching filenames from existing chunks
                        for chunk in chunks:
                            metadata = chunk.get('metadata', {})
                            chunk_filename = str(metadata.get('filename', '')).lower()
                            doc_number = normalized.get('number', '')
                            doc_year = normalized.get('year', '')
                            
                            if doc_number and doc_year and doc_year in chunk_filename and doc_number in chunk_filename:
                                actual_filename = metadata.get('filename')
                                if actual_filename:
                                    mentioned_filenames.add(actual_filename)
                    
                    logger.info(f"Cross-contamination filter: Looking for chunks from {len(mentioned_filenames)} filename(s)")
                    
                    # Filter: Only include chunks from mentioned documents
                    for chunk in chunks:
                        metadata = chunk.get('metadata', {})
                        chunk_filename = str(metadata.get('filename', '')).lower()
                        chunk_doc_number = str(metadata.get('document_number', '')).lower()
                        actual_filename = metadata.get('filename', '')
                        
                        is_from_mentioned = False
                        
                        # Check 1: Exact filename match
                        if actual_filename in mentioned_filenames:
                            is_from_mentioned = True
                        
                        # Check 2: Filename pattern match (number + year in filename)
                        if not is_from_mentioned:
                            for number, year in zip(mentioned_numbers, mentioned_years):
                                if number and year:
                                    if str(year) in chunk_filename and str(number) in chunk_filename:
                                        is_from_mentioned = True
                                        break
                        
                        # Check 3: Metadata match (number + year in document_number)
                        if not is_from_mentioned:
                            for number, year in zip(mentioned_numbers, mentioned_years):
                                if number and year:
                                    number_match = str(number) in chunk_doc_number
                                    year_match = str(year) in chunk_doc_number
                                    if number_match and year_match:
                                        is_from_mentioned = True
                                        break
                        
                        if is_from_mentioned:
                            filtered_chunks.append(chunk)
                        else:
                            logger.debug(f"Filtered out chunk from other document: {metadata.get('filename')}")
                    
                    if filtered_chunks:
                        logger.info(
                            f"CROSS-CONTAMINATION PREVENTION: Filtered {len(chunks)} -> {len(filtered_chunks)} chunks "
                            f"(removed {len(chunks) - len(filtered_chunks)} chunks from other documents)"
                        )
                        chunks = filtered_chunks
                    else:
                        logger.warning(
                            "WARNING: All chunks were filtered out! This might indicate retrieval failure. "
                            "Keeping original chunks to prevent empty result."
                        )
                        # Don't filter if all would be removed - keep original to avoid empty result
                
                # Re-sort chunks by score (boosted chunks should be at top)
                chunks.sort(key=lambda x: x.get('score', x.get('similarity', 0.0)), reverse=True)
                logger.info(f"Re-sorted chunks after document matching boost. Total: {len(chunks)} chunks")
            
            # Step 1.7: Resolve cross-references in legal documents
            try:
                from app.services.reference_resolver import enhance_chunks_with_references
                
                logger.info("Resolving cross-references in chunks...")
                # Get vector service from document service (lazy initialization)
                vector_service = self.document_service._get_vector_service()
                
                # CRITICAL: If query mentions specific document, restrict reference resolution
                # to same document only to prevent cross-contamination
                restrict_references = has_mentioned_documents
                
                if restrict_references:
                    logger.info("Restricting reference resolution to mentioned document(s) only to prevent cross-contamination")
                
                # enhance_chunks_with_references returns (chunks, formatted_context) tuple
                # We only need the expanded chunks
                expanded_chunks, _ = await enhance_chunks_with_references(
                    chunks=chunks,
                    vector_service=vector_service,
                    collection_name=collection_name or settings.CHROMA_COLLECTION_NAME,
                    max_depth=2,  # Resolve up to 2 levels deep
                    restrict_to_source_document=restrict_references  # NEW: Prevent cross-contamination
                )
                chunks = expanded_chunks  # Replace chunks with expanded version
                logger.info(f"Reference resolution complete. Total chunks after expansion: {len(chunks)}")
            except Exception as e:
                logger.warning(f"Reference resolution failed, continuing without it: {str(e)}")
                # Continue with original chunks if reference resolution fails
            
            # Step 1.8: Enhance chunks with additional context (entities, temporal, hierarchical, etc.)
            try:
                logger.info("Enhancing chunks with additional context...")
                enhanced_chunks = context_enhancer.enhance_chunks(
                    chunks=chunks,
                    question=query,
                    intent_info=intent_result
                )
                chunks = enhanced_chunks  # Replace with enhanced chunks
                logger.info(f"Context enhancement complete. Enhanced {len(chunks)} chunks.")
            except Exception as e:
                logger.warning(f"Context enhancement failed, continuing without it: {str(e)}")
                # Continue with original chunks if enhancement fails
            
            # SIMPLIFIED PIPELINE: Use 4 Core Agents
            # Step 1: Retriever Agent - Already completed (chunks retrieved above)
            logger.info("[Simple Pipeline] Step 1: Retrieval complete (Retriever Agent: %d chunks found)", len(chunks))
            
            # Step 2: Reasoning Agent - Interpret context and connect with legal articles
            logger.info("[Simple Pipeline] Step 2: Starting Reasoning Agent...")
            
            reasoning_result = await self.reasoning_agent.reason(
                    query=original_query,
                chunks=chunks
            )
            
            logger.info("[Simple Pipeline] Reasoning complete")
            
            # Step 3: Generate answer using reasoning
            logger.info("[Simple Pipeline] Step 3: Generating answer with LLM...")
            
            # Step 2.1: Format context with citations for LLM generation
            try:
                # Build simple context from reasoning result
                reasoning_text = reasoning_result.get('reasoning', '')
                
                # CRITICAL: Truncate reasoning text untuk mengurangi token usage
                MAX_REASONING_LENGTH = 2000  # chars (approx 500-700 tokens)
                original_reasoning_length = len(reasoning_text)
                if original_reasoning_length > MAX_REASONING_LENGTH:
                    # Keep intro + conclusion (smart truncation)
                    intro = reasoning_text[:MAX_REASONING_LENGTH//2]
                    conclusion = reasoning_text[-MAX_REASONING_LENGTH//2:]
                    reasoning_text = (
                        intro + 
                        "\n\n[... ringkasan reasoning dipotong untuk efisiensi token ...]\n\n" + 
                        conclusion
                    )
                    logger.info(
                        f"Truncated reasoning text: {len(reasoning_text)} chars "
                        f"(was {original_reasoning_length} chars, reduced by {original_reasoning_length - len(reasoning_text)} chars)"
                    )
                
                # CRITICAL: Prioritize chunks from mentioned documents
                # If query mentions specific document, ensure chunks from that document are included
                mentioned_documents = self._extract_documents_from_query(original_query)
                prioritized_chunks = chunks.copy()
                
                if mentioned_documents:
                    # Separate chunks by document match AND pasal/ayat match
                    matching_chunks = []
                    pasal_ayat_chunks = []  # Highest priority: chunks from explicitly mentioned pasal/ayat
                    other_chunks = []
                    
                    for chunk in chunks:
                        metadata = chunk.get('metadata', {})
                        chunk_filename = str(metadata.get('filename', '')).lower()
                        chunk_doc_type = str(metadata.get('document_type', '')).lower()
                        chunk_doc_number = str(metadata.get('document_number', '')).lower()
                        chunk_pasal = metadata.get('pasal', '')
                        chunk_ayat = metadata.get('ayat', '')
                        
                        # Check 1: Explicit pasal/ayat match (HIGHEST PRIORITY)
                        is_pasal_ayat_match = False
                        if mentioned_pasals:
                            for pasal_str in mentioned_pasals:
                                if chunk_pasal and pasal_str.lower() in chunk_pasal.lower():
                                    is_pasal_ayat_match = True
                                    break
                        
                        if not is_pasal_ayat_match and mentioned_ayats:
                            for ayat_str in mentioned_ayats:
                                if chunk_ayat and ayat_str.lower() in chunk_ayat.lower():
                                    is_pasal_ayat_match = True
                                    break
                        
                        if is_pasal_ayat_match:
                            pasal_ayat_chunks.append(chunk)
                            continue
                        
                        # Check 2: Document match
                        is_matching = False
                        for mentioned_doc in mentioned_documents:
                            normalized = mentioned_doc.get('normalized', {})
                            number_variations = normalized.get('number_variations', [])
                            year_variations = normalized.get('year_variations', [])
                            doc_number = normalized.get('number', '')
                            doc_year = normalized.get('year', '')
                            
                            # Check 1: Filename match (e.g., "2025permen6.pdf" contains "2025" and "6")
                            filename_has_number = any(str(nv) in chunk_filename for nv in number_variations if nv)
                            filename_has_year = any(str(yv) in chunk_filename for yv in year_variations)
                            
                            # Check 2: Metadata document_number match
                            number_match = any(str(nv).lower() in chunk_doc_number for nv in number_variations if nv)
                            year_match = any(str(yv) in chunk_doc_number for yv in year_variations)
                            
                            # Check 3: Direct match in filename pattern (e.g., "2025permen6" or "permen6_2025")
                            filename_pattern_match = (
                                doc_year in chunk_filename and 
                                doc_number in chunk_filename
                            )
                            
                            # Match if ANY of these conditions are true
                            if filename_pattern_match or (filename_has_number and filename_has_year) or (number_match and year_match):
                                is_matching = True
                                logger.debug(f"Chunk matched to {mentioned_doc.get('name')}: filename={chunk_filename}, metadata_num={chunk_doc_number}")
                                break
                        
                        if is_matching:
                            matching_chunks.append(chunk)
                        else:
                            other_chunks.append(chunk)
                    
                    # Prioritize: explicit pasal/ayat chunks > document matching chunks > others
                    if pasal_ayat_chunks:
                        logger.info(f"Found {len(pasal_ayat_chunks)} chunks from explicitly mentioned pasal/ayat, prioritizing at TOP")
                    
                    if matching_chunks:
                        logger.info(f"Found {len(matching_chunks)} chunks from mentioned document(s), prioritizing them")
                    
                    # Use ALL pasal/ayat chunks, ALL matching chunks, but limit non-matching for token efficiency
                    total_priority = len(pasal_ayat_chunks) + len(matching_chunks)
                    max_non_matching = max(3, 15 - total_priority)
                    
                    prioritized_chunks = pasal_ayat_chunks + matching_chunks + other_chunks[:max_non_matching]
                    logger.info(f"Final prioritization: {len(pasal_ayat_chunks)} pasal/ayat + {len(matching_chunks)} document + {len(other_chunks[:max_non_matching])} other chunks")
                
                # Adjust max_context_chunks based on reasoning size untuk efisiensi token
                reasoning_size = len(reasoning_text)
                if reasoning_size > 1500:
                    max_context_chunks = min(8, len(prioritized_chunks))
                elif reasoning_size > 800:
                    max_context_chunks = min(10, len(prioritized_chunks))
                else:
                    max_context_chunks = min(15, len(prioritized_chunks))
                
                logger.info(f"Using {max_context_chunks} chunks for context (reasoning size: {reasoning_size} chars)")
                
                context_parts = []
                MAX_CHUNK_TEXT_LENGTH = 800  # Limit per chunk untuk efisiensi token
                
                for i, chunk in enumerate(prioritized_chunks[:max_context_chunks], 1):
                    metadata = chunk.get('metadata', {})
                    text = chunk.get('text', '')
                    
                    # CRITICAL: Truncate chunk text jika terlalu panjang
                    if len(text) > MAX_CHUNK_TEXT_LENGTH:
                        # Smart truncation: keep beginning (usually has Pasal/Ayat/definition)
                        beginning = text[:MAX_CHUNK_TEXT_LENGTH//2]  # First half
                        ending = text[-MAX_CHUNK_TEXT_LENGTH//4:]   # Last quarter
                        text = beginning + "\n[... text dipotong untuk efisiensi ...]\n" + ending
                        logger.debug(f"Truncated chunk {i}: {len(text)} chars (was {len(chunk.get('text', ''))} chars)")
                    
                    # Build citation
                    citation_parts = []
                    if metadata.get('document_type'):
                        citation_parts.append(metadata['document_type'])
                    if metadata.get('document_number'):
                        citation_parts.append(f"Nomor {metadata['document_number']}")
                    if metadata.get('pasal'):
                        citation_parts.append(metadata['pasal'])
                    if metadata.get('ayat'):
                        citation_parts.append(f"Ayat {metadata['ayat']}")
                    if metadata.get('filename'):
                        citation_parts.append(f"({metadata['filename']})")
                    
                    citation = " - ".join(citation_parts) if citation_parts else "Dokumen"
                    context_parts.append(f"[{i}] {citation}\n{text}")
                
                context = "\n\n".join(context_parts)
                
                # Add reasoning to context
                if reasoning_text:
                    context = f"Reasoning:\n{reasoning_text}\n\nDokumen:\n{context}"
                
                logger.info(f"Using simplified context format with reasoning ({len(context_parts)} chunks)")
            except Exception as e:
                logger.warning(f"Context building failed: {str(e)}, using basic format")
                context = "\n\n".join([chunk.get('text', '') for chunk in chunks[:10]])
                # Fallback to standard format
                context, _ = self._format_context_with_citations(chunks)
            
            # Build citations separately for response
            citations = self._extract_citations(chunks)
            
            # Detect if legal document (before generating answer)
            is_legal = any(
                chunk.get("metadata", {}).get("is_legal_document", False)
                for chunk in chunks
            )
            
            # Use simplified system prompt - ENHANCED untuk dokumen spesifik
            if mentioned_documents:
                doc_names = [d.get('name', '') for d in mentioned_documents]
                system_prompt = f"""Anda adalah Asisten Regulasi SPBE yang ahli dalam peraturan pemerintahan digital di Indonesia.

CRITICAL: User menanyakan tentang dokumen spesifik: {', '.join(doc_names)}

PERINGATAN ANTI-CROSS-CONTAMINATION:
- Anda HANYA boleh menggunakan informasi dari dokumen yang disebutkan: {', '.join(doc_names)}
- JANGAN mencampurkan informasi dari dokumen lain yang tidak disebutkan
- Jika Anda melihat informasi tentang dokumen lain (misalnya Peraturan Menteri Kominfo No 16 Tahun 2022 tentang Audit), IGNORE informasi tersebut karena bukan dokumen yang diminta
- Setiap pernyataan faktual HARUS disertai sitasi dari dokumen yang disebutkan

Tugas Anda:
1. WAJIB menggunakan informasi dari dokumen yang disebutkan jika ada dalam konteks
2. HANYA gunakan chunks dari dokumen yang disebutkan - IGNORE chunks dari dokumen lain
3. Cari informasi dari SEMUA chunks yang diberikan yang berasal dari dokumen tersebut
4. WAJIB kutip pasal/ayat untuk setiap pernyataan faktual dengan format: "[Dokumen] Pasal X Ayat (Y)"
5. Jika menemukan informasi dari dokumen tersebut, jelaskan dengan LENGKAP dan DETAIL
6. JANGAN mengatakan "informasi tidak ditemukan" kecuali Anda sudah memeriksa SEMUA chunks dari dokumen tersebut
7. Jika chunks menunjukkan bahwa dokumen tersebut ada (filename match), maka isinya ADA - jangan katakan tidak ada

Format jawaban:
- Jawaban langsung dan jelas tentang isi dokumen yang disebutkan
- Setiap fakta HARUS disertai sitasi lengkap (Pasal/Ayat)
- Jika dokumen tersebut dijelaskan dalam chunks, jelaskan SEMUA poin penting yang ditemukan
- Jangan campurkan dengan informasi dari dokumen lain"""
            else:
                system_prompt = """Anda adalah Asisten Regulasi SPBE yang ahli dalam peraturan pemerintahan digital di Indonesia.

Tugas Anda:
1. Jawab pertanyaan berdasarkan dokumen yang diberikan
2. WAJIB kutip pasal/ayat untuk setiap pernyataan faktual
3. Gunakan SEMUA chunks yang diberikan dalam konteks
4. Jika informasi tidak ditemukan setelah memeriksa semua chunks, katakan secara eksplisit
5. Jangan membuat informasi yang tidak ada di dokumen

Format jawaban:
- Jawaban langsung dan jelas
- Setiap fakta harus disertai sitasi (Pasal/Ayat/Nomor peraturan)
- Jika tidak yakin, periksa semua chunks sebelum menyatakan tidak ada informasi"""
            
            logger.info("[Simple Pipeline] Using simplified system prompt")
            
            # Step 3: Validate context quality before building context
            # Ensure we have minimum quality chunks for generation
            if chunks:
                top_chunk_score = get_score_from_chunk(chunks[0], prioritize_reranker=True)
                high_quality_chunks = [
                    c for c in chunks 
                    if get_score_from_chunk(c, prioritize_reranker=True) >= 0.5
                ]
                
                # Quality check: Need at least 2 high-quality chunks OR top chunk >= 0.6
                if len(high_quality_chunks) < 2 and top_chunk_score < 0.6:
                    avg_score = sum(get_score_from_chunk(c, prioritize_reranker=True) for c in chunks) / len(chunks)
                    logger.warning(
                        f"Insufficient high-quality context: "
                        f"high_quality_chunks={len(high_quality_chunks)}, "
                        f"top_score={top_chunk_score:.4f}, avg_score={avg_score:.4f}"
                    )
                    
                    # Still proceed but log warning - better to give answer than fail silently
                    if avg_score < 0.3:
                        logger.error(f"Very poor retrieval quality (avg={avg_score:.4f}). Consider rejecting answer.")
            else:
                logger.error("No chunks available for context building")
            
            # Step 4: Build context with citations
            context, citations = self._format_context_with_citations(chunks)
            
            # Store original system prompt for format correction later
            original_system_prompt = system_prompt
            
            # Step 5: Build messages
            messages = self.llm.build_chat_messages(
                system_prompt=system_prompt,
                user_query=query,
                context=context,
                history=conversation_history
            )
            
            # Step 5: Generate answer
            if use_streaming:
                # For streaming, caller should handle the iterator
                return {
                    "stream": self.llm.generate_chat_completion_stream(messages),
                    "sources": citations,
                    "is_streaming": True
                }
            else:
                logger.info("[Simple Pipeline] Generating LLM response...")
                llm_response = self.llm.generate_chat_completion(messages)
                answer_text = llm_response["content"]
                
                logger.info("[Simple Pipeline] Answer generated")
                
                # ============ REVISION LOOP ============
                # Step 4: Judge Agent with Revision Loop
                # Judge Agent now acts as decision maker - can trigger revision if score is low
                max_revisions = 2  # Maximum 2 revision attempts
                revision_count = 0
                original_chunks_count = len(chunks)
                revision_history = []
                
                while revision_count <= max_revisions:
                    logger.info(f"[Simple Pipeline] Step 4.{revision_count + 1}: Starting Judge Agent (revision {revision_count})...")
                    judgment_result = await self.judge_agent.judge(
                        query=original_query,
                        answer=answer_text,
                        chunks=chunks
                    )
                    
                    judge_score = judgment_result.get('score', 70)
                    needs_revision = judgment_result.get('needs_revision', False)
                    
                    logger.info(
                        f"[Simple Pipeline] Judgment complete: valid={judgment_result.get('is_valid')}, "
                        f"score={judge_score}/100, needs_revision={needs_revision}"
                    )
                    
                    # Record revision history
                    revision_history.append({
                        "iteration": revision_count,
                        "score": judge_score,
                        "is_valid": judgment_result.get('is_valid', True),
                        "needs_revision": needs_revision,
                        "revision_reason": judgment_result.get('revision_reason', {})
                    })
                    
                    # Decision: Continue revision loop or proceed?
                    if not needs_revision or revision_count >= max_revisions:
                        # ✅ Score acceptable OR max revisions reached
                        if not needs_revision:
                            logger.info(f"[Simple Pipeline] ✅ Score acceptable ({judge_score}/100), proceeding to evaluation")
                        else:
                            logger.warning(
                                f"[Simple Pipeline] ⚠️ Max revisions reached ({max_revisions}). "
                                f"Final score: {judge_score}/100. Proceeding with current answer."
                            )
                        break
                    
                    # ❌ Revision needed - trigger additional retrieval and regenerate
                    revision_count += 1
                    logger.warning(
                        f"[Simple Pipeline] ⚠️ REVISION {revision_count} NEEDED: "
                        f"Score {judge_score} < threshold or issues found. "
                        f"Reason: {judgment_result.get('revision_reason', {})}"
                    )
                    
                    # Step 4.1: Additional Retrieval (triggered by Judge Agent)
                    retrieval_queries = judgment_result.get('retrieval_queries', [])
                    if retrieval_queries:
                        logger.info(f"[Simple Pipeline] Triggering Additional Retrieval with queries: {retrieval_queries}")
                        
                        try:
                            # Use first retrieval query (most important)
                            additional_query = retrieval_queries[0]
                            
                            # Perform additional retrieval
                            additional_search_result = await self.document_service.search_documents(
                                query=additional_query,
                                collection_name=collection_name,
                                top_k=5,  # Get 5 additional chunks
                                similarity_threshold=0.3,  # Lower threshold for additional retrieval
                                enable_hybrid_search=enable_hybrid
                            )
                            
                            additional_chunks = additional_search_result.get("results", [])
                            
                            if additional_chunks:
                                # Add new chunks (avoid duplicates)
                                existing_chunk_ids = {c.get('chunk_id') or c.get('id') for c in chunks}
                                for new_chunk in additional_chunks:
                                    chunk_id = new_chunk.get('chunk_id') or new_chunk.get('id')
                                    if chunk_id not in existing_chunk_ids:
                                        chunks.append(new_chunk)
                                        existing_chunk_ids.add(chunk_id)
                                
                                logger.info(
                                    f"[Simple Pipeline] Additional Retrieval complete: "
                                    f"Added {len(additional_chunks)} new chunks. "
                                    f"Total chunks: {len(chunks)} (was {original_chunks_count})"
                                )
                            else:
                                logger.warning("[Simple Pipeline] Additional Retrieval found no new chunks")
                        
                        except Exception as e:
                            logger.error(f"[Simple Pipeline] Additional Retrieval failed: {e}")
                            # Continue with existing chunks if retrieval fails
                    
                    # Step 4.2: Reasoning Agent - Analisis ulang dengan chunks baru
                    logger.info(f"[Simple Pipeline] Reasoning Agent - Analisis ulang dengan {len(chunks)} chunks...")
                    reasoning_result = await self.reasoning_agent.reason(
                        query=original_query,
                        chunks=chunks
                    )
                    logger.info("[Simple Pipeline] Reasoning complete (revision)")
                    
                    # Step 4.3: Rebuild context with new chunks
                    try:
                        # Rebuild context with reasoning and updated chunks
                        reasoning_text = reasoning_result.get('reasoning', '')
                        
                        # Truncate reasoning if too long
                        MAX_REASONING_LENGTH = 2000
                        if len(reasoning_text) > MAX_REASONING_LENGTH:
                            intro = reasoning_text[:MAX_REASONING_LENGTH//2]
                            conclusion = reasoning_text[-MAX_REASONING_LENGTH//2:]
                            reasoning_text = (
                                intro + 
                                "\n\n[... ringkasan reasoning dipotong untuk efisiensi token ...]\n\n" + 
                                conclusion
                            )
                        
                        # Build context from updated chunks
                        context_parts = []
                        MAX_CHUNK_TEXT_LENGTH = 800
                        max_context_chunks = min(15, len(chunks))
                        
                        for i, chunk in enumerate(chunks[:max_context_chunks], 1):
                            metadata = chunk.get('metadata', {})
                            text = chunk.get('text', '')
                            
                            # Truncate chunk text if too long
                            if len(text) > MAX_CHUNK_TEXT_LENGTH:
                                beginning = text[:MAX_CHUNK_TEXT_LENGTH//2]
                                ending = text[-MAX_CHUNK_TEXT_LENGTH//4:]
                                text = beginning + "\n[... text dipotong untuk efisiensi ...]\n" + ending
                            
                            # Build citation
                            citation_parts = []
                            if metadata.get('document_type'):
                                citation_parts.append(metadata['document_type'])
                            if metadata.get('document_number'):
                                citation_parts.append(f"Nomor {metadata['document_number']}")
                            if metadata.get('pasal'):
                                citation_parts.append(metadata['pasal'])
                            if metadata.get('ayat'):
                                citation_parts.append(f"Ayat {metadata['ayat']}")
                            if metadata.get('filename'):
                                citation_parts.append(f"({metadata['filename']})")
                            
                            citation = " - ".join(citation_parts) if citation_parts else "Dokumen"
                            context_parts.append(f"[{i}] {citation}\n{text}")
                        
                        context = "\n\n".join(context_parts)
                        
                        # Add reasoning to context
                        if reasoning_text:
                            context = f"Reasoning:\n{reasoning_text}\n\nDokumen:\n{context}"
                        
                        # Rebuild messages with updated context
                        messages = self.llm.build_chat_messages(
                            system_prompt=system_prompt,
                            user_query=query,
                            context=context,
                            history=conversation_history
                        )
                        
                        logger.info(f"[Simple Pipeline] Context rebuilt with {len(context_parts)} chunks")
                    
                    except Exception as e:
                        logger.warning(f"[Simple Pipeline] Context rebuild failed: {e}, rebuilding with fallback")
                        # Fallback: rebuild context with standard method
                        try:
                            context, _ = self._format_context_with_citations(chunks)
                            messages = self.llm.build_chat_messages(
                                system_prompt=system_prompt,
                                user_query=query,
                                context=context,
                                history=conversation_history
                            )
                        except Exception as e2:
                            logger.error(f"[Simple Pipeline] Fallback context rebuild also failed: {e2}")
                            # Use previous messages if all rebuilds fail
                    
                    # Step 4.4: LLM Generation - Regenerate answer
                    logger.info(f"[Simple Pipeline] Regenerating answer (revision {revision_count})...")
                    llm_response = self.llm.generate_chat_completion(messages)
                    answer_text = llm_response["content"]
                    logger.info(f"[Simple Pipeline] Answer regenerated (revision {revision_count})")
                    
                    # Loop continues - Judge Agent will verify again
                
                # Rebuild citations after revision (chunks may have changed)
                citations = self._extract_citations(chunks)
                
                # Ensure context is available for format correction (always rebuild after revision)
                # Context may have changed after revision, so rebuild to ensure consistency
                context, _ = self._format_context_with_citations(chunks)
                logger.debug("[Simple Pipeline] Context rebuilt for format correction loop")
                
                # ============ FORMAT CORRECTION LOOP ============
                # Step 5: Evaluator Agent with Format Correction Loop
                # Evaluator Agent can trigger format correction if format is really wrong
                # IMPORTANT: Only if content is OK (Judge Agent score >= 70), only format issues
                max_format_corrections = 1  # Maximum 1 format correction
                format_correction_count = 0
                format_correction_history = []
                
                while format_correction_count <= max_format_corrections:
                    logger.info(f"[Simple Pipeline] Step 5.{format_correction_count + 1}: Starting Evaluator Agent (format correction {format_correction_count})...")
                    evaluation_result = await self.evaluator_agent.evaluate(
                                query=original_query,
                        answer=answer_text,
                        reasoning=reasoning_result,
                        judgment=judgment_result
                    )
                    
                    eval_score = evaluation_result.get('final_score', 70)
                    format_score = evaluation_result.get('format_score', 70)
                    needs_format_correction = evaluation_result.get('needs_format_correction', False)
                    
                    logger.info(
                        f"[Simple Pipeline] Evaluation complete: score={eval_score}/100, "
                        f"format_score={format_score}/100, quality={evaluation_result.get('overall_quality')}, "
                        f"needs_format_correction={needs_format_correction}"
                    )
                    
                    # Record format correction history
                    format_correction_history.append({
                        "iteration": format_correction_count,
                        "format_score": format_score,
                        "final_score": eval_score,
                        "needs_format_correction": needs_format_correction,
                        "format_issues": evaluation_result.get('format_issues', [])
                    })
                    
                    # Decision: Continue format correction loop or proceed?
                    if not needs_format_correction or format_correction_count >= max_format_corrections:
                        # ✅ Format OK OR max corrections reached
                        if not needs_format_correction:
                            logger.info(f"[Simple Pipeline] ✅ Format acceptable (format_score={format_score}/100), proceeding")
                        else:
                            logger.warning(
                                f"[Simple Pipeline] ⚠️ Max format corrections reached ({max_format_corrections}). "
                                f"Final format_score: {format_score}/100. Proceeding with current answer."
                            )
                        break
                    
                    # ❌ Format correction needed - regenerate with format guidelines
                    format_correction_count += 1
                    logger.warning(
                        f"[Simple Pipeline] ⚠️ FORMAT CORRECTION {format_correction_count} NEEDED: "
                        f"Format score {format_score} < threshold. "
                        f"Issues: {evaluation_result.get('format_issues', [])}"
                    )
                    
                    # Step 5.1: Get format guidelines from Evaluator Agent
                    format_guidelines = evaluation_result.get('format_guidelines', [])
                    format_issues = evaluation_result.get('format_issues', [])
                    
                    if format_guidelines:
                        logger.info(f"[Simple Pipeline] Format guidelines: {format_guidelines}")
                        
                        # Step 5.2: Enhance system prompt with format guidelines
                        try:
                            # Build enhanced system prompt with format guidelines
                            format_guidelines_text = "\n".join([f"- {guideline}" for guideline in format_guidelines])
                            
                            enhanced_system_prompt = f"""{original_system_prompt}

=== FORMAT CORRECTION INSTRUCTIONS ===
Evaluator Agent menemukan format issues berikut:
{chr(10).join([f"- {issue}" for issue in format_issues[:3]])}

Format Guidelines yang HARUS diikuti:
{format_guidelines_text}

WAJIB perbaiki format sesuai guidelines di atas. JANGAN ubah konten, hanya perbaiki format."""
                            
                            # Rebuild messages with enhanced system prompt
                            messages = self.llm.build_chat_messages(
                                system_prompt=enhanced_system_prompt,
                                user_query=query,
                                context=context,  # Use same context (no retrieval needed)
                                history=conversation_history
                            )
                            
                            logger.info(f"[Simple Pipeline] System prompt enhanced with format guidelines")
                        
                        except Exception as e:
                            logger.warning(f"[Simple Pipeline] Failed to enhance system prompt: {e}, using previous")
                            # Continue with previous messages if enhancement fails
                    
                    # Step 5.3: LLM Generation - Regenerate with format correction
                    logger.info(f"[Simple Pipeline] Regenerating answer with format correction (iteration {format_correction_count})...")
                    llm_response = self.llm.generate_chat_completion(messages)
                    answer_text = llm_response["content"]
                    logger.info(f"[Simple Pipeline] Answer regenerated with format correction (iteration {format_correction_count})")
                    
                    # Loop continues - Evaluator Agent will evaluate again
                
                logger.info(f"[Simple Pipeline] Format correction complete: {format_correction_count} correction(s) applied")
                
                # Calculate confidence based on judgment and evaluation
                judge_score = judgment_result.get('score', 70) / 100.0
                eval_score = evaluation_result.get('final_score', 70) / 100.0
                combined_confidence = (judge_score + eval_score) / 2.0
                
                # Also calculate traditional confidence for compatibility
                confidence_result = confidence_scorer.calculate_confidence(
                    query=query,
                    chunks=chunks,
                    answer=answer_text,
                    intent=intent_result.get('primary_intent')
                )
                
                # Use higher confidence between combined agent score and traditional score
                final_confidence = max(combined_confidence, confidence_result["confidence"])
                
                accuracy_percentage = round(final_confidence * 100, 2)
                
                # Calculate retrieval quality metrics
                chunk_scores = [get_score_from_chunk(c, prioritize_reranker=True) for c in chunks]
                avg_score = sum(chunk_scores) / len(chunk_scores) if chunk_scores else 0.0
                min_score = min(chunk_scores) if chunk_scores else 0.0
                max_score = max(chunk_scores) if chunk_scores else 0.0
                
                logger.info(f"[Simple Pipeline] Final confidence: {final_confidence:.2%} (from agents: {combined_confidence:.2%}, traditional: {confidence_result['confidence']:.2%})")
                logger.info(f"[Simple Pipeline] Retrieval quality: avg={avg_score:.4f}, min={min_score:.4f}, max={max_score:.4f}")
                
                # Log warning if retrieval quality is poor
                if avg_score < 0.4:
                    logger.warning(f"Poor retrieval quality detected: avg_score={avg_score:.4f} < 0.4. Answer may be less accurate.")
                
                # Simple validation result with revision and format correction info
                validation_result = {
                    "judgment_score": judgment_result.get('score', 70),
                    "evaluation_score": evaluation_result.get('final_score', 70),
                    "format_score": evaluation_result.get('format_score', 70),
                    "is_valid": judgment_result.get('is_valid', True),
                    "overall_quality": evaluation_result.get('overall_quality', 'good'),
                    "reasoning": reasoning_result.get('reasoning', ''),
                    "judgment": judgment_result.get('judgment', ''),
                    "evaluation": evaluation_result.get('evaluation', ''),
                    # Revision information
                    "revision_count": revision_count,
                    "revision_history": revision_history,
                    "needs_revision": judgment_result.get('needs_revision', False),
                    "revision_reason": judgment_result.get('revision_reason', {}),
                    "total_chunks_after_revision": len(chunks),
                    # NEW: Format correction information
                    "format_correction_count": format_correction_count,
                    "format_correction_history": format_correction_history,
                    "needs_format_correction": evaluation_result.get('needs_format_correction', False),
                    "format_correction_reason": evaluation_result.get('format_correction_reason', {}),
                    "format_issues": evaluation_result.get('format_issues', [])
                }
                
                processing_time = (datetime.now() - start_time).total_seconds()
                is_legal = any(citation.get("is_legal_document") for citation in citations)
                
                logger.info("[Simple Pipeline] Pipeline complete!")
                
                return {
                    "answer": answer_text,
                    "sources": citations,
                    "confidence": final_confidence,
                    "accuracy_percentage": accuracy_percentage,
                    "confidence_level": "high" if final_confidence >= 0.70 else "medium" if final_confidence >= 0.50 else "low",
                    "confidence_breakdown": confidence_result["breakdown"],
                    "should_answer": True,  # Always answer with simple pipeline
                    "total_sources": len(citations),
                    "model": llm_response.get("model", "unknown"),
                    "validation": validation_result,
                    "quality_assessment": {
                        "quality_score": evaluation_result.get('final_score', 70) / 100.0,
                        "overall_quality": evaluation_result.get('overall_quality', 'good')
                    },
                    "agent_analysis": {
                        "pipeline": "simple_4_agent_with_revision_and_format_correction",
                        "retrieval": f"{len(chunks)} chunks found (initial: {original_chunks_count})",
                        "reasoning": "completed",
                        "judgment": {
                            "is_valid": judgment_result.get('is_valid', True),
                            "score": judgment_result.get('score', 70),
                            "needs_revision": judgment_result.get('needs_revision', False)
                        },
                        "revision": {
                            "revision_count": revision_count,
                            "max_revisions": max_revisions,
                            "revision_history": revision_history
                        },
                        "evaluation": {
                            "final_score": evaluation_result.get('final_score', 70),
                            "format_score": evaluation_result.get('format_score', 70),
                            "quality": evaluation_result.get('overall_quality', 'good'),
                            "spbe_compliance": evaluation_result.get('spbe_compliance', True)
                        },
                        "format_correction": {
                            "format_correction_count": format_correction_count,
                            "max_format_corrections": max_format_corrections,
                            "format_correction_history": format_correction_history,
                            "needs_format_correction": evaluation_result.get('needs_format_correction', False)
                        }
                    },
                    "retrieval_metrics": {
                        "average_score": round(avg_score, 4),
                        "min_score": round(min_score, 4),
                        "max_score": round(max_score, 4),
                        "total_chunks": len(chunks)
                    },
                    "usage": llm_response.get("usage", {}),
                    "processing_time": processing_time,
                    "is_legal_document": is_legal
                }
        
        except RuntimeError as e:
            # If error is from llm_service (detailed provider error), preserve the message
            error_msg = str(e)
            if "provider tidak dapat digunakan" in error_msg or "provider not available" in error_msg.lower():
                logger.error(f"LLM Provider Error in RAG pipeline:\n{error_msg}")
                # Re-raise with original detailed message
                raise RuntimeError(error_msg)
            else:
                logger.error(f"RuntimeError in RAG pipeline: {error_msg}")
                raise RuntimeError(f"Failed to answer question: {error_msg}")
        except Exception as e:
            logger.error(f"Error in RAG pipeline: {e}")
            raise RuntimeError(f"Failed to answer question: {str(e)}")

    def _format_context_with_citations(
        self,
        chunks: List[Dict[str, Any]]
    ) -> tuple[str, List[Dict[str, Any]]]:
        """
        Format retrieved chunks into context string with citations
        
        Args:
            chunks: List of retrieved chunks with metadata (may include references)
            
        Returns:
            Tuple of (formatted_context, citations_list)
        """
        context_parts = []
        citations = []
        
        for i, chunk in enumerate(chunks, 1):
            metadata = chunk.get("metadata", {})
            text = chunk.get("text", "")
            
            # Use score_normalizer to get validated score with proper priority
            similarity = get_score_from_chunk(chunk, prioritize_reranker=True)
            
            # Check if this is a referenced chunk (from cross-reference resolution)
            is_reference = chunk.get("is_reference", False)
            reference_label = "📎 REFERENSI" if is_reference else "📄 DOKUMEN UTAMA"
            
            # Build citation info with enhanced metadata (validated percentage)
            similarity_percentage = score_to_percentage(similarity)
            
            citation = {
                "id": i,
                "document_id": metadata.get("document_id"),
                "filename": metadata.get("filename", "Unknown"),
                "similarity": round(similarity, 4),
                "similarity_percentage": similarity_percentage,
                "relevance_score": self._calculate_relevance_level(similarity),
                "text_preview": text[:200] + "..." if len(text) > 200 else text,
                "uploaded_at": metadata.get("uploaded_at"),
                "file_size": metadata.get("file_size"),
                "chunk_index": metadata.get("chunk_index", 0),
                "source": metadata.get("source", "shared"),  # "uploaded_file" or "shared"
                "is_uploaded_file": metadata.get("is_uploaded_file", False),
                "is_reference": is_reference  # Flag for cross-referenced content
            }
            
            # Add legal document metadata if available
            if metadata.get("is_legal_document"):
                citation["document_type"] = metadata.get("document_type")
                citation["document_number"] = metadata.get("document_number")
                citation["is_legal_document"] = True
                
                if metadata.get("bab"):
                    citation["bab"] = metadata.get("bab")
                if metadata.get("pasal"):
                    citation["pasal"] = metadata.get("pasal")
                if metadata.get("ayat"):
                    citation["ayat"] = metadata.get("ayat")
                
                # Build context header for legal document
                header_parts = []
                if metadata.get("document_type"):
                    header_parts.append(f"{metadata['document_type']} {metadata.get('document_number', '')}")
                if metadata.get("bab"):
                    header_parts.append(metadata["bab"])
                if metadata.get("pasal"):
                    header_parts.append(metadata["pasal"])
                if metadata.get("ayat"):
                    header_parts.append(f"Ayat {metadata['ayat']}")
                
                header = " | ".join(header_parts) if header_parts else metadata.get("filename")
            else:
                header = metadata.get("context_summary", metadata.get("filename", f"Source {i}"))
            
            # Format context entry with reference label
            context_entry = f"{reference_label} [{i}] {header}\n{text}\n"
            context_parts.append(context_entry)
            citations.append(citation)
        
        context_string = "\n---\n".join(context_parts)
        
        return context_string, citations
    
    def _extract_citations(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Extract citations from chunks without formatting context
        
        Args:
            chunks: List of chunks with metadata
            
        Returns:
            List of citation dictionaries
        """
        citations = []
        
        for i, chunk in enumerate(chunks, 1):
            metadata = chunk.get("metadata", {})
            text = chunk.get("text", "")
            
            # Use score_normalizer to get validated score with proper priority
            similarity = get_score_from_chunk(chunk, prioritize_reranker=True)
            
            # Check if this is a referenced chunk
            is_reference = chunk.get("is_reference", False)
            
            # Build citation info (validated percentage)
            similarity_percentage = score_to_percentage(similarity)
            
            citation = {
                "id": i,
                "document_id": metadata.get("document_id"),
                "filename": metadata.get("filename", "Unknown"),
                "similarity": round(similarity, 4),
                "similarity_percentage": similarity_percentage,
                "relevance_score": self._calculate_relevance_level(similarity),
                "text_preview": text[:200] + "..." if len(text) > 200 else text,
                "uploaded_at": metadata.get("uploaded_at"),
                "file_size": metadata.get("file_size"),
                "chunk_index": metadata.get("chunk_index", 0),
                "source": metadata.get("source", "shared"),
                "is_uploaded_file": metadata.get("is_uploaded_file", False),
                "is_reference": is_reference
            }
            
            # Add legal document metadata if available
            if metadata.get("is_legal_document"):
                citation["document_type"] = metadata.get("document_type")
                citation["document_number"] = metadata.get("document_number")
                citation["is_legal_document"] = True
                
                if metadata.get("bab"):
                    citation["bab"] = metadata.get("bab")
                if metadata.get("pasal"):
                    citation["pasal"] = metadata.get("pasal")
                if metadata.get("ayat"):
                    citation["ayat"] = metadata.get("ayat")
            
            citations.append(citation)
        
        return citations
    
    def expand_query(self, query: str) -> str:
        """
        Expand query for better retrieval (optional enhancement)
        
        Args:
            query: Original query
            
        Returns:
            Expanded query
        """
        # Could use LLM to expand query with synonyms, related terms
        # For now, just return original
        return query
    
    def _normalize_document_metadata(self, doc_type: str, doc_number: str, doc_year: str) -> Dict[str, Any]:
        """
        Normalize document metadata untuk consistent matching
        
        Returns:
            Dict dengan normalized fields dan variations
        """
        import re
        
        # Normalize type
        type_normalized = doc_type.upper().strip()
        type_variations = [type_normalized]
        
        if 'PERATURAN MENTERI' in type_normalized or 'PERMEN' in type_normalized:
            type_variations.extend([
                'PERATURAN MENTERI',
                'PERMEN',
                'PERATURAN MENTERI KOMUNIKASI DAN INFORMATIKA',
                'PERMEN KOMINFO'
            ])
        elif 'PERATURAN PRESIDEN' in type_normalized or 'PERPRES' in type_normalized:
            type_variations.extend(['PERATURAN PRESIDEN', 'PERPRES'])
        elif 'PERATURAN PEMERINTAH' in type_normalized or 'PP' in type_normalized:
            type_variations.extend(['PERATURAN PEMERINTAH', 'PP'])
        
        # Normalize number - extract just the number part
        number_clean = re.sub(r'[^\d]', '', str(doc_number)) if doc_number else ''
        year_clean = re.sub(r'[^\d]', '', str(doc_year)) if doc_year else ''
        
        # Build number variations
        number_variations = []
        if number_clean:
            number_variations.append(number_clean)  # "6"
            number_variations.append(f"{number_clean}/{year_clean}")  # "6/2025"
            number_variations.append(f"{number_clean} Tahun {year_clean}")  # "6 Tahun 2025"
            number_variations.append(f"Nomor {number_clean} Tahun {year_clean}")  # "Nomor 6 Tahun 2025"
            number_variations.append(f"No {number_clean} Tahun {year_clean}")  # "No 6 Tahun 2025"
        
        # Year variations (allow nearby years for typos)
        year_variations = []
        if year_clean:
            year_int = int(year_clean) if year_clean.isdigit() else None
            year_variations.append(year_clean)  # "2025"
            if year_int:
                # Allow ±1 year (typo tolerance)
                year_variations.extend([
                    str(year_int - 1),  # "2024"
                    str(year_int + 1),  # "2026"
                ])
        
        return {
            'type': type_normalized,
            'type_variations': list(set(type_variations)),
            'number': number_clean,
            'number_variations': list(set(number_variations)),
            'year': year_clean,
            'year_variations': list(set(year_variations)),
            'combined': f"{number_clean}/{year_clean}" if number_clean and year_clean else number_clean
        }
    
    def _extract_documents_from_query(self, query: str) -> List[Dict[str, Any]]:
        """
        Extract document references from query dengan normalized format
        
        Returns:
            List of document dicts with type, number, year, keywords, dan variations
        """
        import re
        
        documents = []
        query_lower = query.lower()
        
        # Pattern for Indonesian regulations - ENHANCED
        patterns = [
            # Full format: "PERATURAN MENTERI KOMUNIKASI DAN INFORMATIKA REPUBLIK INDONESIA No 1 Tahun 2023"
            r'(?:peraturan|permen|perpres|pp|uu|se|perda|kepmen)\s+(?:menteri\s+)?(?:komunikasi\s+dan\s+informatika|kominfo|pendayagunaan|dalam\s+negeri|bssn|brin|ppn|bappena|perencanaan\s+pembangunan\s+nasional|[\w\s]+)?\s+(?:republik\s+indonesia\s+)?(?:no\.?|nomor)\s*(\d+)\s+tahun\s+(\d{4})',
            # Short format: "Permen Kominfo No 1 Tahun 2023" or "Permen PPN No 1 Tahun 2023"
            r'(permen|peraturan|perpres|pp|uu|se|perda|kepmen)\s+(?:menteri\s+)?(komunikasi\s+dan\s+informatika|kominfo|pendayagunaan|dalam\s+negeri|bssn|brin|ppn|bappena|perencanaan\s+pembangunan\s+nasional|[\w\s]+)?\s+(?:no\.?|nomor)\s*(\d+)\s+tahun\s+(\d{4})',
            # Abbreviated: "Permen Kominfo 1/2023" or "Permen PPN 1/2023"
            r'(permen|peraturan|perpres|pp|uu|se|perda|kepmen)\s+(?:menteri\s+)?(komunikasi\s+dan\s+informatika|kominfo|pendayagunaan|dalam\s+negeri|bssn|brin|ppn|bappena|perencanaan\s+pembangunan\s+nasional|[\w\s]+)?\s+(\d+)/(\d{4})',
            # Alternative: "Permen Kominfo Nomor 6 Tahun 2025" or "Permen PPN Nomor 6 Tahun 2025"
            r'(permen|peraturan)\s+(?:menteri\s+)?(komunikasi\s+dan\s+informatika|kominfo|ppn|bappena|perencanaan\s+pembangunan\s+nasional)\s+(?:nomor|no\.?)\s*(\d+)\s+tahun\s*(\d{4})',
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, query, re.IGNORECASE)
            for match in matches:
                groups = match.groups()
                
                # Extract document type
                doc_type = groups[0] if groups[0] else ''
                if 'permen' in doc_type.lower() or 'peraturan' in doc_type.lower() and 'menteri' in query_lower:
                    doc_type_full = 'PERATURAN MENTERI'
                elif 'perpres' in doc_type.lower():
                    doc_type_full = 'PERATURAN PRESIDEN'
                elif 'pp' in doc_type.lower():
                    doc_type_full = 'PERATURAN PEMERINTAH'
                elif 'uu' in doc_type.lower():
                    doc_type_full = 'UNDANG-UNDANG'
                else:
                    doc_type_full = doc_type.upper() if doc_type else 'PERATURAN MENTERI'  # Default to PERMEN
                
                # Extract number and year
                if len(groups) >= 4:
                    doc_number = groups[-2] if groups[-2] else ''
                    doc_year = groups[-1] if groups[-1] else ''
                elif len(groups) >= 2:
                    doc_number = groups[-2] if len(groups) >= 3 else ''
                    doc_year = groups[-1] if groups[-1] else ''
                else:
                    continue
                
                # Extract ministry/organization if present
                ministry = ''
                if len(groups) >= 3 and groups[1]:
                    ministry = groups[1]
                elif 'komunikasi' in query_lower or 'informatika' in query_lower or 'kominfo' in query_lower:
                    ministry = 'KOMUNIKASI DAN INFORMATIKA'
                elif 'ppn' in query_lower or 'bappena' in query_lower or ('perencanaan' in query_lower and 'pembangunan' in query_lower and 'nasional' in query_lower):
                    # Map PPN/Bappena to full name
                    ministry = 'PERENCANAAN PEMBANGUNAN NASIONAL/KEPALA BADAN PERENCANAAN PEMBANGUNAN NASIONAL'
                
                # Normalize metadata
                normalized = self._normalize_document_metadata(doc_type_full, doc_number, doc_year)
                
                # Build keywords for matching
                keywords = []
                if 'komunikasi' in query_lower or 'informatika' in query_lower or 'kominfo' in query_lower:
                    keywords.extend(['komunikasi', 'informatika', 'kominfo'])
                elif 'ppn' in query_lower or 'bappena' in query_lower:
                    # Add all variations for PPN/Bappena matching
                    keywords.extend(['ppn', 'bappena', 'perencanaan', 'pembangunan', 'nasional', 'badan perencanaan pembangunan nasional', 'kepala badan perencanaan pembangunan nasional'])
                if ministry:
                    keywords.extend(ministry.lower().split())
                
                documents.append({
                    'type': doc_type_full,
                    'number': normalized['number'],
                    'year': normalized['year'],
                    'ministry': ministry,
                    'keywords': keywords,
                    'name': f"{doc_type_full} {ministry} No {normalized['number']} Tahun {normalized['year']}".strip(),
                    # NEW: Normalized variations untuk flexible matching
                    'normalized': normalized
                })
        
        # Deduplicate
        seen = set()
        unique_docs = []
        for doc in documents:
            key = (doc['type'], doc['number'], doc['year'])
            if key not in seen:
                seen.add(key)
                unique_docs.append(doc)
        
        return unique_docs
    
    def _extract_pasal_ayat_from_query(self, query: str) -> tuple[List[str], List[str]]:
        """
        Extract pasal and ayat numbers mentioned in query
        
        Examples:
        - "rincian dari Pasal 10 dan Pasal 11" -> (["Pasal 10", "Pasal 11"], [])
        - "jelaskan Pasal 5 ayat (1)" -> (["Pasal 5"], ["(1)"])
        - "isi Pasal 10, 11, dan 12" -> (["Pasal 10", "Pasal 11", "Pasal 12"], [])
        
        Returns:
            Tuple of (list of pasal strings, list of ayat strings)
        """
        import re
        
        pasals = []
        ayats = []
        
        # Pattern 1: Explicit "Pasal X" format
        pasal_pattern = r'(?:pasal|pasal\s+)\s*(\d+)'
        pasal_matches = re.finditer(pasal_pattern, query, re.IGNORECASE)
        for match in pasal_matches:
            pasal_num = match.group(1)
            pasal_str = f"Pasal {pasal_num}"
            if pasal_str not in pasals:
                pasals.append(pasal_str)
        
        # Pattern 2: "Pasal X ayat (Y)" format
        pasal_ayat_pattern = r'pasal\s+(\d+)\s+(?:ayat|ayat\s*)\s*\((\d+)\)'
        pasal_ayat_matches = re.finditer(pasal_ayat_pattern, query, re.IGNORECASE)
        for match in pasal_ayat_matches:
            pasal_num = match.group(1)
            ayat_num = match.group(2)
            pasal_str = f"Pasal {pasal_num}"
            ayat_str = f"({ayat_num})"
            if pasal_str not in pasals:
                pasals.append(pasal_str)
            if ayat_str not in ayats:
                ayats.append(ayat_str)
        
        # Pattern 3: Number list after "Pasal" (e.g., "Pasal 10, 11, dan 12")
        pasal_list_pattern = r'pasal\s+(\d+)(?:\s*,\s*(\d+))*(?:\s+dan\s+(\d+))?'
        pasal_list_match = re.search(pasal_list_pattern, query, re.IGNORECASE)
        if pasal_list_match:
            # Extract first pasal
            first_pasal = f"Pasal {pasal_list_match.group(1)}"
            if first_pasal not in pasals:
                pasals.append(first_pasal)
            
            # Extract additional pasals from groups
            for group in pasal_list_match.groups()[1:]:
                if group and group.isdigit():
                    pasal_str = f"Pasal {group}"
                    if pasal_str not in pasals:
                        pasals.append(pasal_str)
        
        # Pattern 4: Standalone ayat references (e.g., "ayat (1), (2)")
        ayat_pattern = r'ayat\s*\((\d+)\)'
        ayat_matches = re.finditer(ayat_pattern, query, re.IGNORECASE)
        for match in ayat_matches:
            ayat_num = match.group(1)
            ayat_str = f"({ayat_num})"
            if ayat_str not in ayats:
                ayats.append(ayat_str)
        
        return (pasals, ayats)
    
    def _calculate_relevance_level(self, similarity: float) -> str:
        """
        Calculate relevance level based on similarity score
        
        Args:
            similarity: Similarity score (0.0-1.0)
            
        Returns:
            Relevance level: "very_high", "high", "medium", "low", "very_low", "invalid"
        """
        # Validate score first
        validated_similarity = validate_score(similarity)
        
        # Check if score is invalid (shouldn't happen after validation, but safety check)
        if validated_similarity != similarity and (similarity < 0.0 or similarity > 1.0):
            logger.warning(f"Invalid similarity score detected: {similarity}, using validated: {validated_similarity}")
        
        if validated_similarity >= 0.85:
            return "very_high"
        elif validated_similarity >= 0.70:
            return "high"
        elif validated_similarity >= 0.50:
            return "medium"
        elif validated_similarity >= 0.20:
            return "low"
        elif validated_similarity >= 0.0:
            return "very_low"
        else:
            return "invalid"


# Global instance
rag_service = RAGService()
