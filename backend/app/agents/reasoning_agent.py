"""
Reasoning Agent
Menafsirkan konteks pertanyaan dan menghubungkannya dengan pasal, ayat, atau regulasi terkait
"""

import logging
from typing import List, Dict, Any
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)


class ReasoningAgent:
    """
    Agent untuk menafsirkan konteks pertanyaan dan menghubungkannya 
    dengan pasal, ayat, atau regulasi terkait
    """
    
    def __init__(self):
        self.name = "Reasoning Agent"
        self.description = "Menafsirkan konteks pertanyaan dan menghubungkannya dengan pasal/ayat/regulasi"
    
    async def reason(
        self, 
        query: str, 
        chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Interpretasi konteks pertanyaan dan hubungkan dengan pasal/ayat/regulasi
        
        Args:
            query: Pertanyaan user
            chunks: Dokumen yang ditemukan oleh Retriever Agent
            
        Returns:
            Reasoning result dengan interpretasi dan koneksi ke pasal/ayat
        """
        try:
            logger.info(f"[Reasoning Agent] Menganalisis {len(chunks)} dokumen untuk query: {query[:50]}...")
            
            # Build context dari dokumen dengan fokus pada pasal/ayat
            context_parts = []
            relevant_articles = []
            
            for i, chunk in enumerate(chunks[:10], 1):  # Analisis max 10 dokumen teratas
                metadata = chunk.get('metadata', {})
                text = chunk.get('text', '')
                
                # Extract pasal/ayat dari metadata
                pasal = metadata.get('pasal', '')
                ayat = metadata.get('ayat', '')
                document_type = metadata.get('document_type', '')
                document_number = metadata.get('document_number', '')
                
                # Build citation lengkap
                citation_parts = []
                if document_type:
                    citation_parts.append(document_type)
                if document_number:
                    citation_parts.append(f"Nomor {document_number}")
                if pasal:
                    citation_parts.append(pasal)
                    relevant_articles.append(pasal)
                if ayat:
                    citation_parts.append(f"Ayat {ayat}")
                
                citation = " - ".join(citation_parts) if citation_parts else "Dokumen"
                
                # Format context dengan highlight pasal/ayat
                context_entry = f"[{i}] {citation}\n{text[:600]}"
                context_parts.append(context_entry)
            
            context = "\n\n".join(context_parts)
            
            # LLM reasoning untuk interpretasi dan koneksi
            system_prompt = """Anda adalah Reasoning Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. INTERPRETASI pertanyaan user dengan jelas
2. IDENTIFIKASI pasal/ayat yang RELEVAN dari dokumen yang ditemukan
3. HUBUNGKAN informasi dari berbagai dokumen jika ada koneksi
4. Berikan RINGKASAN reasoning yang menjelaskan bagaimana pasal/ayat terkait dengan pertanyaan

Fokus pada:
- Pasal dan ayat yang paling relevan dengan pertanyaan
- Koneksi antar regulasi jika ada
- Interpretasi konteks pertanyaan dalam konteks regulasi SPBE"""

            user_prompt = f"""Pertanyaan User:
{query}

Dokumen yang Ditemukan (dengan Pasal/Ayat):
{context}

Lakukan Reasoning:
1. Bagaimana interpretasi pertanyaan ini dalam konteks regulasi SPBE?
2. Pasal/ayat mana yang PALING RELEVAN dengan pertanyaan?
3. Apakah ada koneksi/hubungan antar dokumen yang ditemukan?
4. Berikan ringkasan reasoning yang menjelaskan interpretasi dan koneksi pasal/ayat."""

            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            response = llm_service.generate_chat_completion(messages)
            reasoning_text = response.get("content", "")
            
            logger.info(f"[Reasoning Agent] Reasoning complete. Found {len(set(relevant_articles))} unique pasal/ayat")
            
            return {
                "reasoning": reasoning_text,
                "relevant_articles": list(set(relevant_articles)),  # Unique pasal/ayat
                "chunks_analyzed": len(chunks),
                "interpretation": reasoning_text[:200]  # Preview
            }
            
        except Exception as e:
            logger.error(f"[Reasoning Agent] Error: {e}")
            return {
                "reasoning": f"Error dalam reasoning: {str(e)}",
                "relevant_articles": [],
                "chunks_analyzed": len(chunks),
                "interpretation": "Error"
            }

