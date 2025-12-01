# Services Detail

Dokumen ini menjelaskan detail semua services yang digunakan dalam sistem.

## 📋 Daftar Services

### Core Services
1. **RAG Service** - Orchestrator utama
2. **Document Service** - Document management
3. **Embedding Service** - Embedding generation
4. **LLM Service** - LLM interface
5. **Vector Service** - Vector database operations
6. **Chat Service** - Chat/conversation management

### Supporting Services
7. **Hybrid Search Service** - BM25 + Vector fusion
8. **Query Expander** - Query expansion
9. **Question Classifier** - Intent classification
10. **Context Enhancer** - Context enhancement
11. **Reranker Service** - Result reranking
12. **Confidence Scorer** - Confidence calculation
13. **Guardrails Service** - Input/output validation
14. **Reference Resolver** - Cross-reference resolution

---

## 1. RAG Service

**Location**: `backend/app/services/rag_service.py`

**Purpose**: Orchestrator utama untuk RAG pipeline

### Key Methods

#### `answer_question()`
Main method untuk menjawab pertanyaan user.

**Parameters**:
- `query`: User query
- `collection_name`: Collection to search (optional)
- `top_k`: Number of chunks to retrieve (default: 5)
- `similarity_threshold`: Minimum similarity (default: 0.3)
- `use_streaming`: Stream response (default: False)
- `conversation_history`: Previous messages (optional)
- `attached_files`: Uploaded files dalam conversation (optional)

**Returns**:
```python
{
    "answer": "Generated answer...",
    "sources": [...],
    "confidence": 0.87,
    "accuracy_percentage": 87.5,
    "confidence_level": "high",
    "validation": {...},
    "agent_analysis": {...},
    "usage": {...},
    "processing_time": 3.45
}
```

### Pipeline Flow

1. Question Classification
2. Query Expansion
3. Document Retrieval
4. Reranking (optional)
5. Attached Files Search (if any)
6. Cross-Reference Resolution
7. Context Enhancement
8. Agentic Pipeline (Reasoning → LLM → Judge → Evaluator)
9. Confidence Scoring
10. Response Formatting

---

## 2. Document Service

**Location**: `backend/app/services/document_service.py`

**Purpose**: Document management operations

### Key Methods

#### `upload_document()`
Upload dan process dokumen.

**Process**:
1. Save file
2. Extract text
3. Detect legal document
4. Chunk document
5. Generate embeddings
6. Store in ChromaDB
7. Store metadata in MongoDB

#### `preview_document_chunks()`
Preview chunks sebelum save (untuk editing).

**Returns**: Chunks dengan metadata untuk preview

#### `search_documents()`
Search documents dalam vector database.

**Parameters**:
- `query`: Search query
- `collection_name`: Collection to search
- `top_k`: Number of results
- `similarity_threshold`: Minimum similarity
- `filters`: Metadata filters
- `enable_hybrid_search`: Enable BM25 + Vector fusion

**Returns**: List of chunks dengan scores

### Hybrid Search Integration

- Build BM25 index dari corpus
- Perform BM25 search
- Fuse dengan vector results menggunakan RRF

---

## 3. Embedding Service

**Location**: `backend/app/services/embedding_service.py`

**Purpose**: Generate text embeddings

### Configuration

**Model**: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- **Dimension**: 384
- **Language**: Multilingual (including Indonesian)
- **Max Sequence Length**: 512 tokens

### Key Methods

#### `embed_text(text: str) -> List[float]`
Generate embedding untuk single text.

**Process**:
1. Load model (lazy loading)
2. Encode text menggunakan sentence-transformers
3. Return embedding vector (384-dim)

#### `embed_texts(texts: List[str]) -> List[List[float]]`
Batch embedding untuk multiple texts.

**Optimization**: Batch processing untuk efisiensi

### Model Loading

- **Lazy Loading**: Model loaded saat pertama kali digunakan
- **Caching**: Model tetap di memory setelah loaded
- **Error Handling**: Raise RuntimeError jika model load fails

---

## 4. LLM Service

**Location**: `backend/app/services/llm_service.py`

**Purpose**: Interface ke Groq API untuk LLM

### Configuration

**Provider**: Groq API
**Model**: `llama-3.3-70b-versatile` (default, bisa diubah via env)
**Temperature**: 0.7
**Max Tokens**: 2048
**Top P**: 0.95

### Key Methods

#### `generate_chat_completion()`
Generate chat completion (non-streaming).

**Parameters**:
- `messages`: List of message dicts
- `temperature`: Sampling temperature
- `max_tokens`: Maximum tokens
- `top_p`: Nucleus sampling
- `model`: Model to use (optional)

**Returns**:
```python
{
    "content": "Generated text...",
    "role": "assistant",
    "finish_reason": "stop",
    "model": "llama-3.3-70b-versatile",
    "usage": {
        "prompt_tokens": 1200,
        "completion_tokens": 800,
        "total_tokens": 2000
    }
}
```

#### `generate_chat_completion_stream()`
Generate chat completion dengan streaming.

**Returns**: Iterator of text chunks

#### `build_chat_messages()`
Build messages list untuk chat completion.

**Process**:
1. Add system prompt
2. Add context (if provided)
3. Add conversation history
4. Add current user query

---

## 5. Vector Service

**Location**: `backend/app/services/vector_service.py`

**Purpose**: Vector database operations (ChromaDB)

### Key Methods

#### `add_documents()`
Add documents ke collection.

**Parameters**:
- `collection_name`: Collection name
- `texts`: List of text strings
- `metadatas`: List of metadata dicts
- `ids`: List of IDs (optional)

**Process**:
1. Get or create collection
2. Generate embeddings
3. Clean metadata (remove None values)
4. Add to ChromaDB

#### `search_documents()`
Search documents dalam collection.

**Parameters**:
- `collection_name`: Collection to search
- `query_text`: Search query (text)
- `query_embeddings`: Search query (embeddings, optional)
- `n_results`: Number of results
- `where`: Metadata filters

**Returns**: Documents dengan distances/similarities

#### `get_or_create_collection()`
Get existing collection atau create baru.

**Collection Settings**:
- Distance metric: Cosine similarity
- Metadata: As provided

---

## 6. Chat Service

**Location**: `backend/app/services/chat_service.py`

**Purpose**: Chat/conversation management

### Key Methods

#### `create_conversation()`
Create new conversation.

**Parameters**:
- `user_id`: User ID
- `title`: Conversation title
- `collection_name`: Vector collection (optional)
- `rag_config`: RAG configuration (optional)

#### `chat()`
Process chat message dengan RAG.

**Pipeline**:
1. Input guardrails
2. RAG Service answer
3. Output guardrails
4. Save to database
5. Return response

#### `get_messages()`
Get messages dalam conversation.

**Pagination**: Skip + limit support

---

## 7. Hybrid Search Service

**Location**: `backend/app/services/hybrid_search.py`

**Purpose**: Combine BM25 keyword search dengan vector semantic search

### Key Methods

#### `index_corpus()`
Build BM25 index dari corpus.

**Process**:
1. Tokenize documents
2. Build BM25Okapi index
3. Store corpus untuk search

#### `bm25_search()`
Perform BM25 keyword search.

**Tokenization**:
- Preserve "Pasal X", "Ayat Y" as single tokens
- Indonesian language support
- Smart stemming

#### `reciprocal_rank_fusion()`
Combine vector dan BM25 results menggunakan RRF.

**Formula**:
```
RRF(d) = vector_weight * (1/(k + rank_vector)) + 
         bm25_weight * (1/(k + rank_bm25))
```

**Default Weights**:
- Vector: 0.6
- BM25: 0.4
- k: 60

---

## 8. Query Expander

**Location**: `backend/app/services/query_expander.py`

**Purpose**: Expand query untuk better retrieval

### Expansion Types

#### Acronym Expansion
- "PDH" → "Pakaian Dinas Harian"
- "BSSN" → "Badan Siber dan Sandi Negara"
- dll

#### Synonym Expansion
- "bentuk" → "bentuk opsi bentuk jenis"
- "insiden" → "insiden risiko insiden keamanan"
- Max 3 synonyms per term

#### Context Expansion
- Add conversation history context
- Expand based on previous messages

### Key Methods

#### `expand_with_context()`
Expand query dengan conversation context.

#### `expand_with_synonyms()`
Expand query dengan synonyms.

---

## 9. Question Classifier

**Location**: `backend/app/services/question_classifier.py`

**Purpose**: Classify question intent

### Intents

1. **definition**: Definisi/konsep
2. **factual**: Fakta spesifik
3. **regulatory**: Pertanyaan regulasi
4. **comparison**: Perbandingan
5. **procedure**: Prosedur

### Key Methods

#### `classify()`
Classify question intent.

**Returns**:
```python
{
    "primary_intent": "regulatory",
    "confidence": 0.95,
    "intents": {...},
    "retrieval_strategy": {
        "top_k": 15,
        "similarity_threshold": 0.2
    }
}
```

#### `enhance_query_by_intent()`
Enhance query berdasarkan intent.

---

## 10. Context Enhancer

**Location**: `backend/app/services/context_enhancer.py`

**Purpose**: Enhance chunks dengan additional context

### Enhancements

1. **Temporal Context**: Add time-related info
2. **Hierarchical Context**: Add structure info
3. **Entity Relationships**: Link related entities
4. **Metadata Enrichment**: Add missing metadata

### Key Methods

#### `enhance_chunks()`
Enhance chunks dengan context.

**Process**:
1. Extract entities dari chunks
2. Add temporal relationships
3. Add hierarchical structure
4. Enrich metadata

---

## 11. Reranker Service

**Location**: `backend/app/services/reranker_service.py`

**Purpose**: Re-rank results dengan CrossEncoder

### Configuration

**Model**: CrossEncoder (optional)
**Purpose**: Improve precision dengan semantic reranking

### Key Methods

#### `rerank()`
Re-rank documents berdasarkan query.

**Parameters**:
- `query`: Original query
- `documents`: List of documents
- `top_k`: Number of results to keep
- `return_scores`: Return reranker scores

**Returns**: Re-ranked documents dengan scores

**Fallback**: Jika reranker tidak available, return original results

---

## 12. Confidence Scorer

**Location**: `backend/app/services/confidence_scorer.py`

**Purpose**: Calculate confidence score

### Factors

1. **Similarity Scores**: Average similarity dari chunks
2. **Citation Completeness**: Percentage of cited chunks
3. **Answer Quality**: Based on answer characteristics
4. **Intent Match**: How well answer matches intent

### Key Methods

#### `calculate_confidence()`
Calculate confidence score.

**Returns**:
```python
{
    "confidence": 0.87,
    "breakdown": {
        "similarity": 0.85,
        "citations": 0.90,
        "answer_quality": 0.85
    }
}
```

---

## 13. Guardrails Service

**Location**: `backend/app/services/guardrails_service.py`

**Purpose**: Input/output validation untuk safety

### Key Methods

#### `check_query_safety()`
Check query safety (input guardrails).

**Returns**:
```python
{
    "action": "allow",  # allow/block/modify
    "reason": "...",
    "modified_query": "..."  # if modified
}
```

#### `check_response_safety()`
Check response safety (output guardrails).

**Same format as input guardrails**

---

## 14. Reference Resolver

**Location**: `backend/app/services/reference_resolver.py`

**Purpose**: Resolve cross-references dalam legal documents

### Key Methods

#### `enhance_chunks_with_references()`
Resolve cross-references dan expand chunks.

**Process**:
1. Detect references dalam chunks (e.g., "lihat Pasal 10")
2. Search referenced pasal/ayat
3. Expand chunks dengan referenced text
4. Max depth: 2 levels

**Parameters**:
- `chunks`: List of chunks
- `vector_service`: Vector service untuk search
- `collection_name`: Collection to search
- `max_depth`: Maximum reference depth
- `restrict_to_source_document`: Prevent cross-contamination

**Returns**: Expanded chunks dengan references resolved

---

## 🔗 Service Dependencies

```
RAG Service
  ├── Document Service
  │     ├── Vector Service
  │     ├── Embedding Service
  │     └── Hybrid Search Service
  ├── LLM Service
  ├── Query Expander
  ├── Question Classifier
  ├── Context Enhancer
  ├── Reranker Service
  ├── Confidence Scorer
  ├── Guardrails Service
  ├── Reference Resolver
  └── Agents
        ├── Reasoning Agent → LLM Service
        ├── Judge Agent → LLM Service
        └── Evaluator Agent → LLM Service

Chat Service
  ├── RAG Service
  └── Guardrails Service

Document Service
  ├── Embedding Service
  ├── Vector Service
  └── Hybrid Search Service
```

## 📊 Service Initialization

### Singleton Pattern

Kebanyakan services menggunakan singleton pattern:
- Global instance: `rag_service`, `embedding_service`, dll
- Lazy initialization untuk heavy resources (LLM, embedding model)

### Error Handling

- Services return error responses, bukan raise exceptions langsung
- Logging untuk debugging
- Fallback mechanisms untuk optional services

---

**Next**: [Embedding Model dan Vector Database](./05_EMBEDDING_DAN_VECTOR_DB.md)  
**Previous**: [Sistem Agentic dan Agents](./03_AGENTIC_SYSTEM.md)

