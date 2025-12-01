# Dokumentasi Sistem SPBE Knowledge Assistant

Selamat datang di dokumentasi lengkap sistem SPBE Knowledge Assistant. Dokumentasi ini menjelaskan seluruh proses, komponen, dan arsitektur sistem secara detail dan terstruktur.

## 📚 Daftar Isi Dokumentasi

### 0. [Latar Belakang dan Justifikasi Solusi](./00_LATAR_BELAKANG_DAN_JUSTIFIKASI.md)
   - Latar belakang masalah yang dihadapi
   - Mengapa solusi RAG + Agentic System dipilih
   - Perbandingan dengan sistem alternatif
   - Kelebihan dan justifikasi teknologi yang digunakan

### 1. [Arsitektur Umum Sistem](./00_ARSITEKTUR_UMUM.md)
   - Overview arsitektur sistem
   - Komponen utama dan hubungannya
   - Technology stack
   - Arsitektur layering

### 2. [Proses Upload Dokumen](./01_PROSES_UPLOAD_DOKUMEN.md)
   - Alur lengkap upload dokumen
   - Proses ekstraksi teks
   - Chunking dan preprocessing
   - Penyimpanan ke vector database
   - Metadata extraction

### 3. [Proses RAG dan Chat User](./02_PROSES_RAG_DAN_CHAT.md)
   - Alur query user sampai response
   - Query expansion dan classification
   - Retrieval process
   - RAG pipeline
   - Output generation

### 4. [Sistem Agentic dan Agents](./03_AGENTIC_SYSTEM.md)
   - Overview sistem agentic
   - 4 Core Agents (Retriever, Reasoning, Judge, Evaluator)
   - Agent pipeline flow
   - Agent coordination

### 5. [Services Detail](./04_SERVICES_DETAIL.md)
   - Document Service
   - RAG Service
   - Embedding Service
   - LLM Service
   - Hybrid Search Service
   - Dan services lainnya

### 6. [Embedding Model dan Vector Database](./05_EMBEDDING_DAN_VECTOR_DB.md)
   - Embedding model configuration
   - Vector database (ChromaDB)
   - Indexing dan retrieval
   - Hybrid search mechanism

## 🚀 Cara Membaca Dokumentasi

### Untuk Developer Baru:
1. Mulai dari **Latar Belakang dan Justifikasi** untuk memahami mengapa solusi ini dipilih
2. Lanjut ke **Arsitektur Umum** untuk memahami big picture
3. Lanjut ke **Proses Upload Dokumen** untuk memahami bagaimana data masuk
4. Baca **Proses RAG dan Chat** untuk memahami alur utama aplikasi
5. Pelajari **Sistem Agentic** untuk memahami AI agents
6. Deep dive ke **Services Detail** untuk implementasi spesifik

### Untuk Maintenance:
- Gunakan **Services Detail** sebagai referensi cepat
- **Embedding dan Vector DB** untuk troubleshooting retrieval issues
- **Proses RAG dan Chat** untuk debug flow

### Untuk Integration:
- **Arsitektur Umum** untuk understanding API boundaries
- **Proses Upload Dokumen** untuk document ingestion APIs
- **Proses RAG dan Chat** untuk chat API integration

## 📋 Diagram Alur Utama

### Alur Upload Dokumen
```
User Upload → File Validation → Text Extraction → 
Chunking → Embedding Generation → Vector Storage → 
Metadata Storage → Complete
```

### Alur Chat/RAG
```
User Query → Query Expansion → Intent Classification → 
Hybrid Search → Retrieval → Agentic Pipeline → 
LLM Generation → Response → User
```

### Agentic Pipeline
```
Query → Retriever Agent → Reasoning Agent → 
LLM Generation → Judge Agent → Evaluator Agent → 
Final Response
```

## 🔗 Cross-References

Setiap dokumen saling terhubung dengan referensi ke dokumen lain untuk memudahkan navigasi dan pemahaman yang lebih dalam.

## 📝 Catatan Penting

1. **Versi Sistem**: Dokumentasi ini untuk versi 2.0.0
2. **Technology Stack**: FastAPI, Vue.js 3, ChromaDB, MongoDB, Groq API
3. **Domain**: Sistem Pemerintahan Berbasis Elektronik (SPBE) - Regulasi Indonesia

## 🛠️ Kontribusi

Jika menemukan kesalahan atau ingin menambahkan informasi, silakan update dokumentasi ini dengan struktur yang sama.

---

**Terakhir Diupdate**: 2025-01-XX  
**Versi Dokumentasi**: 1.0.0

