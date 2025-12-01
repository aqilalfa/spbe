# Embedding Model dan Vector Database

Dokumen ini menjelaskan embedding model, vector database (ChromaDB), dan mekanisme indexing serta retrieval.

## 📋 Overview

Sistem menggunakan:
- **Embedding Model**: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
- **Vector Database**: ChromaDB (Persistent mode)
- **Search Strategy**: Hybrid (Vector + BM25)

## 🤖 Embedding Model

### Model Configuration

**Model**: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
**Location**: `backend/app/services/embedding_service.py`

**Specifications**:
- **Dimension**: 384
- **Max Sequence Length**: 512 tokens
- **Language Support**: Multilingual (50+ languages, including Indonesian)
- **Purpose**: Semantic similarity search

**Why This Model?**
- Multilingual support untuk Indonesian text
- Efficient (384-dim, fast inference)
- Good performance untuk regulatory documents
- Pre-trained untuk paraphrase similarity

### Model Loading

```python
# Lazy loading - loaded saat pertama kali digunakan
model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
```

**Characteristics**:
- Loaded once dan cached in memory
- Thread-safe untuk concurrent requests
- Error handling untuk load failures

### Embedding Generation

#### Single Text Embedding

```python
embedding = embedding_service.embed_text("text here")
# Returns: List[float] with 384 dimensions
```

**Process**:
1. Text normalization (if needed)
2. Encode menggunakan SentenceTransformer
3. Return numpy array converted to list

#### Batch Embedding

```python
embeddings = embedding_service.embed_texts(["text1", "text2", ...])
# Returns: List[List[float]] - List of 384-dim vectors
```

**Optimization**:
- Batch processing untuk efisiensi
- Progress bar disabled untuk production
- Automatic batching untuk large lists

### Embedding Quality

**For Legal Documents**:
- Preserves semantic meaning dari pasal/ayat
- Good untuk cross-lingual search
- Handles formal language well

**Limitations**:
- 384-dim: Good balance antara quality dan efficiency
- Max 512 tokens: Long documents perlu chunking
- No domain-specific fine-tuning (general purpose model)

---

## 🗄️ Vector Database (ChromaDB)

### Configuration

**Database**: ChromaDB
**Mode**: Persistent (local filesystem)
**Location**: `backend/app/database.py`

**Storage Path**: `./chromadb_data`
**Collection**: `spbe_regulations` (default)

### ChromaDB Setup

```python
# Persistent client
client = chromadb.PersistentClient(path="./chromadb_data")

# Collection settings
collection = client.get_or_create_collection(
    name="spbe_regulations",
    metadata={"hnsw:space": "cosine"}  # Cosine similarity
)
```

### Collection Structure

#### Default Collection: `spbe_regulations`

**For Shared Documents**:
- All SPBE regulations
- Public documents
- Shared knowledge base

#### Personal Collections: `personal_user_{user_id}`

**For Private Documents**:
- User-specific collections
- Private documents per user
- Isolated vector space

### Data Storage Format

```python
{
    "id": "chunk-uuid",
    "text": "chunk text content...",
    "embedding": [0.123, 0.456, ...],  # 384-dim vector
    "metadata": {
        "document_id": "doc-uuid",
        "filename": "document.pdf",
        "chunk_index": 0,
        "total_chunks": 150,
        
        # Legal document specific:
        "is_legal_document": true,
        "document_type": "PERATURAN MENTERI",
        "document_number": "6",
        "document_year": "2025",
        "bab": "Bab II",
        "pasal": "Pasal 5",
        "ayat": "(1)",
        
        # General metadata:
        "file_size": 1024000,
        "uploaded_at": "2025-01-XX",
        "source": "shared",  # or "personal"
        "is_uploaded_file": false
    }
}
```

### Indexing Process

#### 1. Document Upload
```
File → Extract Text → Chunk → Generate Embeddings → Store
```

#### 2. Chunk Storage

**For Each Chunk**:
1. Generate embedding (384-dim vector)
2. Create metadata dict
3. Generate unique ID (UUID)
4. Add to ChromaDB collection

**Batch Insertion**:
```python
collection.add(
    ids=["id1", "id2", ...],
    embeddings=[[...], [...], ...],
    documents=["text1", "text2", ...],
    metadatas=[{...}, {...}, ...]
)
```

### Search Process

#### Vector Search

```python
# Query embedding
query_embedding = embedding_service.embed_text(query)

# Search
results = collection.query(
    query_embeddings=[query_embedding],
    n_results=top_k,
    where={...}  # Metadata filters
)
```

**Returns**:
```python
{
    "ids": [["id1", "id2", ...]],
    "distances": [[0.15, 0.23, ...]],  # Lower = more similar
    "documents": [["text1", "text2", ...]],
    "metadatas": [[{...}, {...}, ...]]
}
```

**Distance Metric**: Cosine similarity
- Range: 0.0 (identical) to 2.0 (opposite)
- Convert to similarity: `similarity = 1.0 - distance`

#### Metadata Filtering

**Supported Filters**:
```python
{
    "filename": "document.pdf",
    "document_type": "PERATURAN MENTERI",
    "document_number": "6",
    "pasal": "Pasal 5",
    "ayat": "(1)",
    "is_legal_document": true
}
```

**Operators**:
- Exact match: `{"key": "value"}`
- Multiple values: `{"key": {"$in": ["val1", "val2"]}}`
- Comparison: `{"key": {"$gte": 10}}`

---

## 🔍 Hybrid Search

### Overview

Kombinasi **Vector Search** (semantic) dan **BM25** (keyword) untuk optimal retrieval.

**Location**: `backend/app/services/hybrid_search.py`

### BM25 Index

**Library**: `rank_bm25`

**Indexing Process**:
1. Tokenize documents
2. Build BM25Okapi index
3. Store corpus untuk search

**Tokenization**:
- Preserve "Pasal X", "Ayat Y" as single tokens
- Indonesian language support
- Smart stemming
- Acronym handling

### Reciprocal Rank Fusion (RRF)

**Formula**:
```
RRF(d) = vector_weight * (1/(k + rank_vector)) + 
         bm25_weight * (1/(k + rank_bm25))
```

**Default Parameters**:
- `k`: 60 (RRF constant)
- `vector_weight`: 0.6 (60%)
- `bm25_weight`: 0.4 (40%)

**Benefits**:
- BM25: Perfect untuk exact matches (Pasal X, Ayat Y)
- Vector: Captures semantic meaning
- Combined: Best of both worlds

### Hybrid Search Flow

```
Query
  │
  ├──> Vector Search (ChromaDB)
  │     └──> Top K results with similarity scores
  │
  └──> BM25 Search
        └──> Top K results with BM25 scores
        │
        ▼
  Reciprocal Rank Fusion
        │
        ▼
  Final Ranked Results
```

**Example**:
- Vector search: Finds semantically similar chunks
- BM25 search: Finds exact keyword matches
- RRF: Combines both untuk optimal ranking

---

## 📊 Indexing Strategy

### Chunking Strategy

#### Legal Documents

**Structured Chunking**:
- Preserve legal structure (Bab → Pasal → Ayat)
- Chunk size: 1024 chars (preserve complete Pasal/Ayat)
- Overlap: 200 chars (context continuity)

**Metadata Extraction**:
- Document type, number, year
- Bab, Pasal, Ayat
- Full citation info

#### Regular Documents

**Sliding Window**:
- Chunk size: 1024 chars
- Overlap: 200 chars
- No structure preservation

### Embedding Storage

**Efficiency**:
- Embeddings stored in ChromaDB
- No need to regenerate untuk search
- Fast retrieval dengan pre-computed vectors

**Storage Size**:
- 384 floats per chunk
- ~1.5 KB per chunk embedding
- Efficient untuk large collections

---

## 🔧 Configuration

### Embedding Model

**Location**: `backend/app/config.py`

```python
EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EMBEDDING_DIMENSION: int = 384
```

### ChromaDB

**Location**: `backend/app/config.py`

```python
CHROMA_HOST: str = "localhost"
CHROMA_PORT: int = 8001
CHROMA_COLLECTION_NAME: str = "spbe_regulations"
```

**Note**: System uses persistent mode (local filesystem), not server mode.

### Hybrid Search

**Weights**:
- Vector: 0.6 (default)
- BM25: 0.4 (default)
- Adjustable per query

---

## 📈 Performance Considerations

### Vector Search Performance

**Optimization**:
- HNSW index untuk fast approximate search
- Cosine similarity (efficient)
- Batch queries untuk multiple searches

**Limitations**:
- 384-dim: Good balance, but not highest quality
- Approximate search: May miss exact matches
- No semantic understanding beyond embedding

### BM25 Performance

**Strengths**:
- Fast exact keyword matching
- No embedding needed
- Perfect untuk legal references

**Limitations**:
- No semantic understanding
- Language-dependent tokenization
- May miss synonyms

### Hybrid Benefits

**Combined**:
- Vector: Semantic understanding
- BM25: Exact matches
- RRF: Optimal ranking
- 15-25% improvement over vector-only

---

## 🔍 Retrieval Strategies

### 1. Standard Retrieval

**Use Case**: General queries
- Vector search → Hybrid fusion → Results

### 2. Document-Specific Retrieval

**Use Case**: Query mentions specific document
- Filename-based search
- Aggressive retrieval (50-100 chunks)
- Filter cross-contamination

### 3. Pasal/Ayat Explicit Retrieval

**Use Case**: Query mentions Pasal/Ayat
- Metadata filtering
- Maximum priority
- Explicit retrieval

### 4. Multi-Document Retrieval

**Use Case**: Query mentions multiple documents
- Search all mentioned documents
- Merge results
- Synthesize information

---

## 🛠️ Maintenance

### Collection Management

**List Collections**:
```python
collections = vector_service.list_collections()
```

**Delete Collection**:
```python
client.delete_collection(name="collection_name")
```

**Get Collection Info**:
```python
collection = client.get_collection(name="collection_name")
count = collection.count()
```

### Monitoring

**Metrics**:
- Collection size (document count)
- Average chunk length
- Embedding generation time
- Search performance

---

## 🚀 Future Enhancements

1. **Fine-tuned Embeddings**: Domain-specific fine-tuning untuk SPBE
2. **Multi-vector Search**: Multiple embeddings per chunk
3. **Dense + Sparse**: Combine dense (vector) dengan sparse (BM25) lebih optimal
4. **Reranking**: Add cross-encoder reranking
5. **Query Embeddings**: Different embedding untuk queries vs documents

---

**Previous**: [Services Detail](./04_SERVICES_DETAIL.md)  
**Back to**: [README Dokumentasi](./README_DOKUMENTASI.md)

