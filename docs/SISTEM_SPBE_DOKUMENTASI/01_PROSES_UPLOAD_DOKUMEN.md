# Proses Upload Dokumen

Dokumen ini menjelaskan alur lengkap dari upload dokumen sampai penyimpanan ke vector database.

## 📋 Overview

Sistem ini menggunakan 2-phase upload process:
1. **Preview Phase**: Upload → Extract → Chunk → Preview (belum disimpan)
2. **Save Phase**: Edit chunks (optional) → Save ke database

## 🔄 Alur Lengkap Upload Dokumen

```
┌─────────────┐
│   User      │
│  Upload     │
│   File      │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  API Endpoint: POST /api/v1/documents/upload     │
│  (Document Preview - belum disimpan)            │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1: File Validation                         │
│  - Check extension (pdf, docx, txt, md, etc)     │
│  - Check file size (max 100MB)                   │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 2: Save to Temporary Storage              │
│  - Save file to uploads/ directory               │
│  - Generate temporary document ID                 │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 3: Text Extraction                         │
│  DocumentService.preview_document_chunks()       │
│  ┌─────────────────────────────────────────┐    │
│  │ extract_text_from_file()                │    │
│  │ - PDF: PyPDF2 atau pdfplumber            │    │
│  │ - DOCX: python-docx                     │    │
│  │ - TXT: Direct read                       │    │
│  │ - MD: Direct read                        │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 4: Legal Document Detection                │
│  is_legal_document() check:                      │
│  - Pattern matching untuk regulasi Indonesia     │
│  - Deteksi: Perpres, Permen, PP, UU, SE, dll     │
│  - Extract metadata: type, number, year          │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 5: Document Chunking                       │
│  ┌─────────────────────────────────────────┐    │
│  │ Legal Document (Detected):               │    │
│  │ process_document_intelligent()          │    │
│  │ - Structured chunking by Pasal/Ayat      │    │
│  │ - Preserve legal structure               │    │
│  │ - Extract: bab, pasal, ayat metadata      │    │
│  │                                          │    │
│  │ Regular Document:                        │    │
│  │ chunk_text()                             │    │
│  │ - Sliding window (chunk_size=1024)        │    │
│  │ - Overlap=200                            │    │
│  │ - Preserve context                       │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 6: Generate Embeddings (Preview Only)     │
│  - Embedding Service:                            │
│    sentence-transformers/paraphrase-multilingual │
│  - Generate embedding untuk preview              │
│  - Dimension: 384                                │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 7: Build Preview Response                  │
│  - Return chunks dengan metadata                 │
│  - Temporary ID untuk tracking                   │
│  - User dapat edit chunks sebelum save           │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌─────────────┐
│   Frontend  │
│  Preview &  │
│   Edit      │
│  Chunks     │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  API Endpoint: POST /api/v1/documents/save-chunks│
│  (Save ke database)                               │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 8: Validate Edited Chunks                  │
│  - Validate chunk structure                      │
│  - Check metadata completeness                   │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 9: Generate Final Embeddings                │
│  - EmbeddingService.embed_texts()                │
│  - Batch processing untuk efisiensi             │
│  - Store embeddings dengan chunk IDs             │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 10: Store in ChromaDB (Vector DB)         │
│  VectorStorageService.add_documents()            │
│  ┌─────────────────────────────────────────┐    │
│  │ - Collection: spbe_regulations (default)│    │
│  │ - Text + Metadata + Embedding            │    │
│  │ - Chunk IDs: UUID-based                  │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 11: Store Metadata in MongoDB              │
│  - Document metadata:                            │
│    * document_id, filename, file_size           │
│    * chunks_count, uploaded_at                   │
│    * document_type, document_number (legal)      │
│  - Link ke ChromaDB chunks                       │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 12: Cleanup & Response                     │
│  - Remove temporary file                         │
│  - Return success response dengan document ID    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
     [Complete]
```

## 📝 Detail Setiap Step

### Step 1: File Validation

**Location**: `backend/app/api/documents.py` → `upload_document_for_preview()`

```python
# Validasi extension
file_ext = file.filename.split(".")[-1].lower()
if file_ext not in settings.allowed_extensions_list:
    raise HTTPException(400, "File type not allowed")

# Validasi ukuran
if file_size > settings.MAX_UPLOAD_SIZE:  # 100MB
    raise HTTPException(400, "File too large")
```

**Allowed Extensions**: `pdf, docx, doc, txt, md, html, json, csv`

### Step 2: Save to Temporary Storage

**Location**: `backend/app/services/document_service.py` → `preview_document_chunks()`

```python
# Generate temporary ID
temp_id = str(uuid.uuid4())

# Save file
file_path = self.upload_dir / f"{temp_id}_{filename}"
with open(file_path, "wb") as f:
    shutil.copyfileobj(file.file, f)
```

### Step 3: Text Extraction

**Location**: `backend/app/utils/document_processor.py` → `extract_text_from_file()`

**Supported Formats**:
- **PDF**: PyPDF2 atau pdfplumber
- **DOCX**: python-docx
- **TXT/MD**: Direct file read
- **HTML**: BeautifulSoup (if needed)

**Text Cleaning**:
- Remove extra whitespace
- Normalize line breaks
- Handle encoding issues

### Step 4: Legal Document Detection

**Location**: `backend/app/utils/legal_document_processor.py` → `is_legal_document()`

**Detection Patterns**:
```python
# Pattern untuk regulasi Indonesia
patterns = [
    r"PERATURAN\s+(PRESIDEN|MENTERI|PEMERINTAH)",
    r"UNDANG-UNDANG\s+NOMOR",
    r"SURAT\s+EDARAN",
    r"PERATURAN\s+DAERAH",
    # dll
]
```

**Metadata Extraction**:
- `document_type`: Perpres, Permen, PP, UU, SE, dll
- `document_number`: Nomor peraturan
- `document_year`: Tahun peraturan

### Step 5: Document Chunking

#### Legal Document Chunking
**Location**: `backend/app/utils/legal_document_processor.py` → `process_document_intelligent()`

**Strategy**: Structured chunking
- Chunk berdasarkan struktur dokumen: Bab → Pasal → Ayat
- Preserve legal structure
- Extract metadata: `bab`, `pasal`, `ayat`
- Chunk size: 1024 chars (preserve complete Pasal/Ayat)
- Overlap: 200 chars (untuk context continuity)

#### Regular Document Chunking
**Location**: `backend/app/utils/document_processor.py` → `chunk_text()`

**Strategy**: Sliding window
- Chunk size: 1024 chars
- Overlap: 200 chars
- Preserve context across chunks

**Chunk Metadata**:
```python
{
    "chunk_index": 0,
    "total_chunks": N,
    "text": "...",
    "metadata": {
        "filename": "...",
        "document_id": "...",
        # Legal document specific:
        "is_legal_document": True/False,
        "document_type": "...",
        "document_number": "...",
        "pasal": "Pasal 5",
        "ayat": "(1)",
        # dll
    }
}
```

### Step 6: Generate Embeddings (Preview)

**Location**: `backend/app/services/embedding_service.py`

**Model**: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **Dimension**: 384
- **Language Support**: Multilingual (including Indonesian)
- **Purpose**: Semantic search

```python
# Generate embeddings
embeddings = embedding_service.embed_texts(chunk_texts)
# Returns: List[List[float]] - List of 384-dim vectors
```

### Step 7: Build Preview Response

**Response Format**:
```json
{
    "temp_id": "uuid-here",
    "filename": "document.pdf",
    "chunks": [
        {
            "index": 0,
            "text": "chunk text...",
            "char_count": 1024,
            "metadata": {...}
        },
        ...
    ],
    "total_chunks": 150,
    "is_legal_document": true
}
```

### Step 8-12: Save Process

**Location**: `backend/app/api/documents.py` → `save_edited_chunks()`

**Process**:
1. Validate edited chunks dari request
2. Generate final embeddings untuk semua chunks
3. Store di ChromaDB dengan `VectorStorageService.add_documents()`
4. Store metadata di MongoDB
5. Return success response

## 🗄️ Storage Details

### ChromaDB Storage

**Collection**: `spbe_regulations` (default)

**Structure**:
```python
{
    "id": "chunk-uuid",
    "text": "chunk text...",
    "embedding": [0.123, 0.456, ...],  # 384-dim vector
    "metadata": {
        "document_id": "...",
        "filename": "...",
        "chunk_index": 0,
        "pasal": "Pasal 5",
        "ayat": "(1)",
        # dll
    }
}
```

### MongoDB Storage

**Collection**: `documents`

**Structure**:
```python
{
    "_id": ObjectId("..."),
    "document_id": "uuid",
    "filename": "document.pdf",
    "file_size": 1024000,
    "chunks_count": 150,
    "document_type": "PERATURAN MENTERI",
    "document_number": "6",
    "is_legal_document": true,
    "uploaded_at": ISODate("..."),
    "collection_name": "spbe_regulations"
}
```

## 🔍 Quality Metrics

Sistem mencatat quality metrics untuk monitoring:
- Average quality score per chunk
- Min/max quality scores
- Invalid chunk count (jika ada)

## 🎯 Best Practices

1. **Legal Documents**: Gunakan structured chunking untuk preserve legal structure
2. **Chunk Size**: 1024 chars optimal untuk legal documents (preserve Pasal/Ayat)
3. **Overlap**: 200 chars untuk context continuity
4. **Metadata**: Extract sebanyak mungkin metadata untuk filtering
5. **Embedding**: Generate embeddings sekali saat save (bukan preview)

## 🐛 Error Handling

- **File too large**: Return 400 dengan message
- **Unsupported format**: Return 400 dengan list allowed formats
- **Extraction failure**: Log error, return 500
- **Storage failure**: Rollback, return 500

---

**Next**: [Proses RAG dan Chat User](./02_PROSES_RAG_DAN_CHAT.md)  
**Previous**: [Arsitektur Umum](./00_ARSITEKTUR_UMUM.md)

