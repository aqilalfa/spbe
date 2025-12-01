# Proses RAG dan Chat User

Dokumen ini menjelaskan alur lengkap dari query user sampai response yang diberikan kembali, termasuk semua proses retrieval, agentic pipeline, dan generation.

## 📋 Overview

RAG (Retrieval-Augmented Generation) pipeline dengan 4-agent system untuk menjawab pertanyaan tentang regulasi SPBE dengan akurasi tinggi dan anti-hallucination.

## 🔄 Alur Lengkap Chat/RAG Process

```
┌─────────────┐
│   User      │
│   Query     │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  API Endpoint: POST /api/v1/chat/ask            │
│  atau POST /api/v1/chat/conversations/{id}/msgs │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 0A: Input Guardrails (Layer 1)             │
│  GuardrailsService.check_query_safety()          │
│  - Check for harmful content                     │
│  - Validate query format                         │
│  - Return: allow/block/modify                     │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 0B: Question Classification                │
│  QuestionClassifier.classify()                  │
│  ┌─────────────────────────────────────────┐    │
│  │ Intent Detection:                        │    │
│  │ - definition: Definisi/konsep            │    │
│  │ - factual: Fakta spesifik                │    │
│  │ - regulatory: Pertanyaan regulasi         │    │
│  │ - comparison: Perbandingan                │    │
│  │ - procedure: Prosedur                     │    │
│  └─────────────────────────────────────────┘    │
│  Returns: primary_intent, confidence, strategy │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 0C: Query Expansion                        │
│  QueryExpander.expand_with_context()            │
│  ┌─────────────────────────────────────────┐    │
│  │ 1. Expand acronyms (PDH, BSSN, dll)     │    │
│  │ 2. Add synonyms (expand_with_synonyms)   │    │
│  │ 3. Enhance by intent                     │    │
│  │                                          │    │
│  │ Example:                                  │    │
│  │ "audit aplikasi" →                       │    │
│  │ "audit aplikasi khusus audit sistem"      │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1: Document Retrieval                     │
│  DocumentService.search_documents()             │
│  ┌─────────────────────────────────────────┐    │
│  │ 1.1: Vector Search (ChromaDB)            │    │
│  │    - Query embedding                     │    │
│  │    - Cosine similarity search            │    │
│  │    - Get top K results                   │    │
│  │                                          │    │
│  │ 1.2: Hybrid Search (if enabled)          │    │
│  │    - BM25 keyword search                 │    │
│  │    - Reciprocal Rank Fusion (RRF)        │    │
│  │    - Combine vector + BM25               │    │
│  │                                          │    │
│  │ 1.3: Document-Specific Retrieval         │    │
│  │    - Jika query mention dokumen spesifik │    │
│  │    - Aggressive retrieval dari dokumen   │    │
│  │    - Filter cross-contamination          │    │
│  │                                          │    │
│  │ 1.4: Pasal/Ayat Explicit Retrieval      │    │
│  │    - Jika query mention Pasal/Ayat      │    │
│  │    - Metadata filter untuk pasal/ayat   │    │
│  │    - Maximum priority                   │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1.5: Reranking (Optional)                  │
│  RerankerService.rerank()                        │
│  - CrossEncoder reranking untuk precision       │
│  - Re-rank berdasarkan original query           │
│  - Keep top 8 results                            │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1.6: Attached Files Search (if any)      │
│  - Search in uploaded files dalam conversation  │
│  - Calculate similarity dengan query embedding  │
│  - Apply boosting (60% boost)                   │
│  - Merge dengan main docs                       │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1.7: Cross-Reference Resolution           │
│  ReferenceResolver.enhance_chunks_with_refs()    │
│  ┌─────────────────────────────────────────┐    │
│  │ - Deteksi cross-references dalam chunks│    │
│  │   (e.g., "lihat Pasal 10")              │    │
│  │ - Resolve references ke chunks lain    │    │
│  │ - Expand chunks dengan referenced text  │    │
│  │ - Max depth: 2 levels                  │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 1.8: Context Enhancement                  │
│  ContextEnhancer.enhance_chunks()                │
│  ┌─────────────────────────────────────────┐    │
│  │ - Add temporal context                   │    │
│  │ - Add hierarchical context                │    │
│  │ - Add entity relationships                │    │
│  │ - Enhance metadata                        │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  AGENTIC PIPELINE (4 Agents)                    │
│  ┌─────────────────────────────────────────┐   │
│  │ Step 2: Reasoning Agent                  │   │
│  │ ReasoningAgent.reason()                  │   │
│  │ - Interpretasi query dalam konteks SPBE  │   │
│  │ - Identifikasi pasal/ayat relevan        │   │
│  │ - Koneksi antar regulasi                 │   │
│  │ - Generate reasoning summary             │   │
│  └─────────────────────────────────────────┘   │
│                    │                            │
│                    ▼                            │
│  ┌─────────────────────────────────────────┐   │
│  │ Step 3: LLM Generation                   │   │
│  │ LLMService.generate_chat_completion()    │   │
│  │ ┌────────────────────────────────────┐  │   │
│  │ │ System Prompt:                     │  │   │
│  │ │ - Legal document awareness         │  │   │
│  │ │ - Anti-hallucination instructions  │  │   │
│  │ │ - Multi-document synthesis         │  │   │
│  │ │ - Citation requirements             │  │   │
│  │ └────────────────────────────────────┘  │   │
│  │                                          │   │
│  │ Context Building:                        │   │
│  │ - Prioritize chunks dari mentioned docs │   │
│  │ - Explicit pasal/ayat chunks on top     │   │
│  │ - Add reasoning text                    │   │
│  │ - Truncate untuk token efficiency       │   │
│  │                                          │   │
│  │ Generate:                                │   │
│  │ - Model: llama-3.3-70b-versatile        │   │
│  │ - Temperature: 0.7                      │   │
│  │ - Max tokens: 2048                       │   │
│  └─────────────────────────────────────────┘   │
│                    │                            │
│                    ▼                            │
│  ┌─────────────────────────────────────────┐   │
│  │ Step 4: Judge Agent                      │   │
│  │ JudgeAgent.judge()                        │   │
│  │ - Verifikasi jawaban vs sumber hukum     │   │
│  │ - Check halusinasi                       │   │
│  │ - Score validitas (0-100)                │   │
│  │ - Identify issues                        │   │
│  └─────────────────────────────────────────┘   │
│                    │                            │
│                    ▼                            │
│  ┌─────────────────────────────────────────┐   │
│  │ Step 5: Evaluator Agent                  │   │
│  │ EvaluatorAgent.evaluate()                 │   │
│  │ - Evaluasi konsistensi dengan SPBE       │   │
│  │ - Check format peraturan Indonesia       │   │
│  │ - Final score (0-100)                     │   │
│  │ - Recommendations                        │   │
│  └─────────────────────────────────────────┘   │
└──────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 6: Confidence Scoring                      │
│  ConfidenceScorer.calculate_confidence()         │
│  - Calculate confidence dari multiple factors   │
│  - Combine agent scores                          │
│  - Determine confidence level                    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 7: Output Guardrails (Layer 2)            │
│  GuardrailsService.check_response_safety()       │
│  - Validate response safety                      │
│  - Check for harmful content                     │
│  - Final validation                             │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 8: Response Formatting                     │
│  ┌─────────────────────────────────────────┐    │
│  │ Build response dengan:                     │    │
│  │ - answer: Generated text                   │    │
│  │ - sources: Citation list                  │    │
│  │ - confidence: Confidence score             │    │
│  │ - validation: Agent validation results    │    │
│  │ - agent_analysis: Pipeline analysis       │    │
│  │ - usage: Token usage stats                │    │
│  └─────────────────────────────────────────┘    │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────┐
│  Step 9: Save to Database                        │
│  ChatService.save_message()                      │
│  - Save user query ke MongoDB                    │
│  - Save assistant response                       │
│  - Update conversation                           │
└──────┬───────────────────────────────────────────┘
       │
       ▼
┌─────────────┐
│   User      │
│  Response   │
└─────────────┘
```

## 📝 Detail Setiap Step

### Step 0A: Input Guardrails

**Location**: `backend/app/services/guardrails_service.py`

**Purpose**: Validasi input user sebelum processing

**Checks**:
- Harmful content detection
- Query format validation
- Length limits

**Actions**:
- `allow`: Proceed normally
- `block`: Reject query
- `modify`: Modify query (future)

### Step 0B: Question Classification

**Location**: `backend/app/services/question_classifier.py`

**Intents**:
1. **definition**: "Apa itu SPBE?", "Definisi aplikasi khusus"
2. **factual**: "Siapa yang bertanggung jawab untuk audit?"
3. **regulatory**: "Berdasarkan Perpres 95, apa saja..."
4. **comparison**: "Perbedaan antara A dan B"
5. **procedure**: "Bagaimana cara melakukan X"

**Retrieval Strategy**:
- `definition`: Lower threshold, prioritize definition chunks
- `factual`: Higher top_k, strict citation
- `regulatory`: Aggressive document-specific retrieval
- `comparison`: Multiple documents retrieval
- `procedure`: Sequential/step chunks

### Step 0C: Query Expansion

**Location**: `backend/app/services/query_expander.py`

**Expansion Types**:
1. **Acronym Expansion**: "PDH" → "Pakaian Dinas Harian"
2. **Synonym Expansion**: "bentuk" → "bentuk opsi bentuk jenis"
3. **Context Expansion**: Add conversation history context
4. **Intent Enhancement**: Add keywords based on intent

### Step 1: Document Retrieval

**Location**: `backend/app/services/document_service.py` → `search_documents()`

#### 1.1 Vector Search (ChromaDB)

```python
# Generate query embedding
query_embedding = embedding_service.embed_text(query)

# Search in ChromaDB
results = vector_service.query(
    collection_name="spbe_regulations",
    query_embeddings=[query_embedding],
    n_results=top_k
)
```

#### 1.2 Hybrid Search

**Location**: `backend/app/services/hybrid_search.py`

**Process**:
1. Index corpus untuk BM25
2. Perform BM25 search
3. Perform vector search
4. Reciprocal Rank Fusion (RRF):
   ```
   RRF(d) = 0.6 * (1/(60 + rank_vector)) + 
            0.4 * (1/(60 + rank_bm25))
   ```

**Benefits**:
- BM25: Exact matches, legal references (Pasal X)
- Vector: Semantic meaning
- Combined: Best of both worlds

#### 1.3 Document-Specific Retrieval

**When**: Query mentions specific document (e.g., "Permen Kominfo No 6 Tahun 2025")

**Process**:
1. Extract document info dari query
2. Filename-based search (most reliable)
3. Metadata-based search (fallback)
4. Aggressive retrieval (50-100 chunks from document)
5. Boost chunks from mentioned document
6. Filter cross-contamination

#### 1.4 Pasal/Ayat Explicit Retrieval

**When**: Query mentions Pasal/Ayat (e.g., "jelaskan Pasal 10 ayat (1)")

**Process**:
1. Extract pasal/ayat numbers dari query
2. Build metadata filters
3. Query with filters untuk explicit retrieval
4. Maximum priority (score = 1.0)

### Step 1.5: Reranking

**Location**: `backend/app/services/reranker_service.py`

**Model**: CrossEncoder (optional)

**Purpose**: Improve precision dengan semantic reranking

**Process**:
- Re-rank berdasarkan original query (not expanded)
- Keep top 8 results

### Step 1.6: Attached Files Search

**When**: User uploads files dalam conversation

**Process**:
1. Generate embeddings untuk file chunks
2. Calculate similarity dengan query
3. Apply 60% boost (prioritize uploaded files)
4. Merge dengan main docs (max 8 total)

### Step 1.7: Cross-Reference Resolution

**Location**: `backend/app/services/reference_resolver.py`

**Purpose**: Resolve cross-references dalam legal documents

**Example**: Chunk mentions "lihat Pasal 10" → Resolve to Pasal 10 content

**Process**:
1. Detect references dalam chunks
2. Search referenced pasal/ayat
3. Expand chunks dengan referenced text
4. Max depth: 2 levels (prevent infinite loops)

### Step 1.8: Context Enhancement

**Location**: `backend/app/services/context_enhancer.py`

**Enhancements**:
- **Temporal Context**: Add time-related info
- **Hierarchical Context**: Add structure info
- **Entity Relationships**: Link related entities
- **Metadata Enrichment**: Add missing metadata

### Step 2: Reasoning Agent

**Location**: `backend/app/agents/reasoning_agent.py`

**Purpose**: Interpretasi query dan koneksi ke pasal/ayat

**Output**:
```json
{
    "reasoning": "Interpretasi dan koneksi...",
    "relevant_articles": ["Pasal 5", "Pasal 10"],
    "connections": "Koneksi antar regulasi..."
}
```

**Process**:
1. Analyze chunks untuk pasal/ayat
2. LLM reasoning untuk interpretasi
3. Identify relevant articles
4. Connect multiple documents jika ada

### Step 3: LLM Generation

**Location**: `backend/app/services/llm_service.py` + `rag_service.py`

**Model**: Groq API - llama-3.3-70b-versatile

**System Prompt**: Enhanced dengan:
- Legal document awareness
- Anti-hallucination instructions
- Multi-document synthesis guidelines
- Citation requirements
- Hierarchy differentiation (Penanggung Jawab vs Pelaksana)

**Context Building**:
- Prioritize chunks dari mentioned documents
- Explicit pasal/ayat chunks on top
- Add reasoning text
- Truncate untuk token efficiency (max 800 chars per chunk)

### Step 4: Judge Agent

**Location**: `backend/app/agents/judge_agent.py`

**Purpose**: Verifikasi jawaban vs sumber hukum

**Checks**:
- Keselarasan dengan sumber (40%)
- Tidak ada halusinasi (30%)
- Dasar hukum jelas (30%)

**Output**:
```json
{
    "is_valid": true/false,
    "score": 85,
    "issues": ["issue1", "issue2"],
    "judgment": "Verification text..."
}
```

### Step 5: Evaluator Agent

**Location**: `backend/app/agents/evaluator_agent.py`

**Purpose**: Evaluasi konsistensi dengan standar SPBE

**Checks**:
- Konsistensi dengan standar SPBE (40%)
- Format peraturan Indonesia (30%)
- Kualitas struktur jawaban (30%)

**Output**:
```json
{
    "final_score": 90,
    "consistency_score": 95,
    "spbe_compliance": true,
    "recommendations": ["..."],
    "overall_quality": "excellent"
}
```

### Step 6: Confidence Scoring

**Location**: `backend/app/services/confidence_scorer.py`

**Factors**:
- Similarity scores dari chunks
- Agent validation scores
- Citation completeness
- Answer quality

**Calculation**:
```python
combined_confidence = (judge_score + eval_score) / 2.0
final_confidence = max(combined_confidence, traditional_score)
```

### Step 7: Output Guardrails

**Location**: `backend/app/services/guardrails_service.py`

**Purpose**: Final validation sebelum response

**Checks**: Same as input guardrails

### Step 8: Response Formatting

**Response Structure**:
```json
{
    "answer": "Generated answer text...",
    "sources": [
        {
            "id": 1,
            "filename": "document.pdf",
            "pasal": "Pasal 5",
            "ayat": "(1)",
            "similarity": 0.85,
            "text_preview": "..."
        }
    ],
    "confidence": 0.87,
    "accuracy_percentage": 87.5,
    "confidence_level": "high",
    "validation": {
        "judgment_score": 85,
        "evaluation_score": 90,
        "is_valid": true
    },
    "agent_analysis": {
        "pipeline": "simple_4_agent",
        "reasoning": "completed",
        "judgment": {...},
        "evaluation": {...}
    },
    "usage": {
        "prompt_tokens": 1200,
        "completion_tokens": 800,
        "total_tokens": 2000
    },
    "processing_time": 3.45
}
```

## 🎯 Key Features

### Anti-Hallucination
- Strict citation requirements
- Confidence penalty untuk missing citations
- Explicit "not found" statements
- Out-of-scope refusal

### Multi-Document Synthesis
- Detect multiple documents dalam query
- Search semua dokumen yang disebutkan
- Synthesize information dengan jelas
- Differentiate hierarchy (Penanggung Jawab vs Pelaksana)

### Document-Specific Queries
- Aggressive retrieval untuk mentioned documents
- Prevent cross-contamination
- Explicit pasal/ayat retrieval
- Priority boosting

## ⚡ Performance Optimizations

1. **Token Efficiency**: Truncate chunks (max 800 chars) untuk efisiensi
2. **Reasoning Truncation**: Keep intro + conclusion (max 2000 chars)
3. **Chunk Prioritization**: Limit non-matching chunks
4. **Caching**: Future: cache frequent queries

## 🔍 Monitoring

- Processing time per step
- Token usage
- Confidence scores
- Agent execution stats

---

**Next**: [Sistem Agentic dan Agents](./03_AGENTIC_SYSTEM.md)  
**Previous**: [Proses Upload Dokumen](./01_PROSES_UPLOAD_DOKUMEN.md)

