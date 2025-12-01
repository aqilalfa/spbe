# Arsitektur Sistem SPBE RAG Pipeline

Dokumen ini menjelaskan arsitektur lengkap sistem RAG untuk regulasi SPBE dengan fokus pada pipeline **non-linear** yang melibatkan multiple retrieval paths, agentic reasoning loops, dan iterative refinement mechanisms.

## 📋 Overview

Sistem menggunakan arsitektur **hybrid adaptive RAG** dengan komponen-komponen berikut:
- **Pre-Retrieval Phase**: Query understanding, expansion, dan classification
- **Multi-Path Retrieval Phase**: Parallel retrieval dari berbagai sumber
- **Agentic Reasoning Phase**: Non-linear reasoning loop dengan iterative refinement
- **Evaluation & Refinement Phase**: Quality assessment dengan feedback loops

## 🏗️ Arsitektur Sistem Non-Linear

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        USER QUERY                                        │
└────────────────────┬────────────────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                    PRE-RETRIEVAL PHASE                                  │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Input Guardrails                                                │   │
│  │  - Safety checks                                                 │   │
│  │  - Format validation                                             │   │
│  └──────────────────┬──────────────────────────────────────────────┘   │
│                     │                                                    │
│                     ▼                                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Question Classifier                                            │   │
│  │  - Intent detection (definition/factual/regulatory/comparison)│   │
│  │  - Complexity assessment                                       │   │
│  │  - Retrieval strategy selection                                │   │
│  └──────────────────┬──────────────────────────────────────────────┘   │
│                     │                                                    │
│                     ▼                                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Query Expander                                                  │   │
│  │  - Acronym expansion (PPN, Bappena, BSSN, dll)                 │   │
│  │  - Synonym expansion                                            │   │
│  │  - Context-aware expansion                                      │   │
│  │  - Document mention detection                                   │   │
│  └──────────────────┬──────────────────────────────────────────────┘   │
└─────────────────────┼────────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  MULTI-PATH RETRIEVAL PHASE                             │
│                                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                │
│  │ PATH 1:      │  │ PATH 2:      │  │ PATH 3:      │                │
│  │ Vector       │  │ BM25         │  │ Document-    │                │
│  │ Search       │  │ Keyword      │  │ Specific     │                │
│  │              │  │ Search       │  │ Retrieval    │                │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                │
│         │                 │                  │                         │
│         │  ChromaDB       │  Corpus Index   │  Filename/Metadata     │
│         │  Embeddings     │  Tokenized      │  Filters                │
│         │                 │                 │                          │
│         └─────────┬───────┴────────────────┴───────────┐            │
│                   │                                       │            │
│                   ▼                                       ▼            │
│         ┌──────────────────────────────────────────┐   ┌──────────┐ │
│         │      Hybrid Search (RRF Fusion)          │   │ Aggressive│ │
│         │  - Reciprocal Rank Fusion                 │   │ Retrieval │ │
│         │  - Score normalization                   │   │ (50-100    │ │
│         │  - Combine vector + BM25                │   │ chunks)   │ │
│         └──────────────────┬───────────────────────────┘ └──────────┘ │
│                            │                              │             │
│                            └──────────────┬───────────────┘             │
│                                           │                             │
│                                           ▼                             │
│                            ┌──────────────────────────┐                │
│                            │     Reranker Service      │                │
│                            │  - CrossEncoder reranking │                │
│                            │  - Min-Max normalization │                │
│                            │  - Top-k selection       │                │
│                            └──────────┬───────────────┘                │
│                                       │                                 │
│                                       ▼                                 │
│                            ┌──────────────────────────┐                │
│                            │  Attached Files Search   │                │
│                            │  (if conversation has     │                │
│                            │   uploaded files)        │                │
│                            └──────────┬───────────────┘                │
│                                       │                                 │
│                                       ▼                                 │
│                            ┌──────────────────────────┐                │
│                            │ Cross-Reference          │                │
│                            │ Resolution                │                │
│                            │ - Detect references      │                │
│                            │ - Resolve to chunks      │                │
│                            │ - Max depth: 2 levels   │                │
│                            └──────────┬───────────────┘                │
│                                       │                                 │
│                                       ▼                                 │
│                            ┌──────────────────────────┐                │
│                            │ Context Enhancement       │                │
│                            │ - Temporal context        │                │
│                            │ - Hierarchical context    │                │
│                            │ - Entity relationships   │                │
│                            └──────────┬───────────────┘                │
└───────────────────────────────────────┼─────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  AGENTIC REASONING PHASE                                │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              RETRIEVER AGENT (Conceptual)                       │   │
│  │  - Quality validation                                           │   │
│  │  - Context quality check                                        │   │
│  │  - Chunk filtering (min threshold)                             │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              REASONING AGENT                                    │   │
│  │  Input: Query + Chunks                                          │   │
│  │  Process:                                                       │   │
│  │  - Interpret query dalam konteks SPBE                           │   │
│  │  - Identify relevant pasal/ayat                                │   │
│  │  - Connect multiple regulations                                │   │
│  │  Output: Reasoning + Relevant Articles                         │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              LLM GENERATION                                     │   │
│  │  Input: Query + Chunks + Reasoning                             │   │
│  │  System Prompt:                                                 │   │
│  │  - Legal document awareness                                    │   │
│  │  - Anti-hallucination instructions                            │   │
│  │  - Multi-document synthesis                                    │   │
│  │  - Citation requirements                                       │   │
│  │  Output: Generated Answer                                      │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │              JUDGE AGENT                                       │   │
│  │  Input: Query + Answer + Chunks                                 │   │
│  │  Process:                                                       │   │
│  │  - Verify answer vs sources (40%)                              │   │
│  │  - Check hallucination (30%)                                   │   │
│  │  - Validate citations (30%)                                    │   │
│  │  Output: Validation + Score + Issues                           │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             │         ┌──────────────────────┐          │
│                             │         │  Is Quality          │          │
│                             │         │  Sufficient?         │          │
│                             │         └──────┬───────────────┘          │
│                             │                │                           │
│                  ┌─────────┴──────────┐     │                           │
│                  │                    │     │                           │
│                  │ YES                │     │ NO                        │
│                  │                    │     │                           │
│                  ▼                    ▼     │                           │
│  ┌──────────────────────────┐   ┌──────────────────────────────┐      │
│  │  EVALUATOR AGENT         │   │  ITERATIVE REFINEMENT         │      │
│  │  Input: Query + Answer + │   │  (Max 2 iterations)          │      │
│  │         Reasoning +      │   │                              │      │
│  │         Judgment         │   │  ┌────────────────────────┐  │      │
│  │  Process:                 │   │  │ Enhanced Query        │  │      │
│  │  - SPBE consistency (40%) │   │  │ Generation            │  │      │
│  │  - Format compliance (30%)│   │  │ - Add missing context │  │      │
│  │  - Structure quality (30%) │   │  │ - Refine search terms │  │      │
│  │  Output: Final Score +    │   │  └──────────┬───────────┘  │      │
│  │          Recommendations  │   │             │              │      │
│  └──────────────────────────┘   │             ▼              │      │
│                                 │  ┌────────────────────────┐  │      │
│                                 │  │ Additional Retrieval  │  │      │
│                                 │  │ - Targeted search     │  │      │
│                                 │  │ - Missing pasal/ayat  │  │      │
│                                 │  └──────────┬───────────┘  │      │
│                                 │             │              │      │
│                                 │             └──────┬───────┘      │
│                                 │                    │              │
│                                 └────────────────────┼──────────────┘
│                                                      │
│                                                      ▼
│                                      ┌──────────────────────────┐
│                                      │  Re-run: Reasoning →     │
│                                      │           LLM → Judge    │
│                                      └──────────────────────────┘
│                                                      │
│                                                      ▼
└──────────────────────────────────────────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                  CONFIDENCE & VALIDATION PHASE                         │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Confidence Scorer                                             │   │
│  │  - Combine agent scores (judge + evaluator)                    │   │
│  │  - Traditional confidence calculation                          │   │
│  │  - Final confidence score                                      │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Output Guardrails                                             │   │
│  │  - Response safety validation                                  │   │
│  │  - Harmful content check                                       │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
│                             │                                            │
│                             ▼                                            │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Response Formatting                                            │   │
│  │  - Answer + Sources                                             │   │
│  │  - Confidence metrics                                           │   │
│  │  - Validation results                                           │   │
│  │  - Agent analysis                                              │   │
│  └──────────────────────────┬──────────────────────────────────────┘   │
└─────────────────────────────┼────────────────────────────────────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   USER RESPONSE  │
                    └──────────────────┘
```

## 🔄 Iterative Refinement Loop (Detail)

Sistem menggunakan **iterative refinement mechanism** ketika Judge Agent menentukan bahwa kualitas jawaban belum memadai:

```
┌─────────────────────────────────────────────────────────────────────┐
│                    JUDGE AGENT EVALUATION                           │
│                                                                     │
│  Checks:                                                            │
│  ✓ Alignment dengan sumber (40%)                                   │
│  ✓ Tidak ada halusinasi (30%)                                      │
│  ✓ Dasar hukum jelas (30%)                                         │
│                                                                     │
│  Score: [0-100]                                                     │
└───────────────────────────┬─────────────────────────────────────────┘
                            │
                            ▼
                ┌───────────────────────────┐
                │  Quality Assessment       │
                │                           │
                │  Score >= 70?            │
                └───┬───────────────────┬───┘
                    │                   │
                  YES│                   │NO
                    │                   │
                    ▼                   ▼
        ┌───────────────────┐  ┌────────────────────────┐
        │  Proceed to       │  │  ITERATIVE REFINEMENT   │
        │  Evaluator Agent  │  │  Loop                   │
        └───────────────────┘  │                         │
                              │  1. Identify Gaps      │
                              │  2. Generate Enhanced   │
                              │     Query               │
                              │  3. Additional Retrieval│
                              │  4. Re-run Pipeline     │
                              │                         │
                              │  Max Iterations: 2      │
                              └────────────────────────┘
```

## 🛤️ Multi-Path Retrieval Strategy

Sistem menggunakan **tiga jalur retrieval parallel** yang kemudian digabung:

### Path 1: Vector Search (Semantic)

```
User Query → Query Embedding (sentence-transformers) → ChromaDB Vector Search
                                                                      │
                                                                      ▼
                                                            Top-k chunks dengan
                                                            similarity scores
```

### Path 2: BM25 Keyword Search

```
User Query → Tokenization → BM25 Index → Keyword Matching
                                                      │
                                                      ▼
                                             Top-k chunks dengan
                                             BM25 relevance scores
```

### Path 3: Document-Specific Retrieval

```
Query dengan Document Mention → Document Extraction → Filename Pattern Matching
                                                                │
                                                                ▼
                                                    Metadata Filtering
                                                                │
                                                                ▼
                                                    Aggressive Retrieval
                                                    (50-100 chunks dari dokumen)
```

### Fusion Strategy: Reciprocal Rank Fusion (RRF)

```
Vector Results (ranked) ───┐
                          ├──→ RRF Score Calculation ──→ Normalized Scores
BM25 Results (ranked) ────┘          │
                                     │
                                     ▼
                              Reranker (CrossEncoder)
                                     │
                                     ▼
                              Final Top-k Chunks
```

## 🤖 Agentic Pipeline (Non-Linear Flow)

Pipeline agentic menggunakan **sequential execution dengan feedback loops**:

### Normal Flow (Single Pass)

```
Retriever → Reasoning → LLM Generation → Judge → Evaluator → Final Response
```

### Iterative Flow (Multi-Turn)

```
Retriever → Reasoning → LLM Generation → Judge
                                        │
                                        ├──→ Quality OK? → Evaluator → Final
                                        │
                                        └──→ Quality Poor? → Enhanced Query
                                                             │
                                                             ▼
                                                    Additional Retrieval
                                                             │
                                                             ▼
                                                    Re-run: Reasoning → 
                                                    LLM → Judge
                                                             │
                                                             ▼
                                                    Final Response
```

### Agent Responsibilities

1. **Retriever Agent (Conceptual)**
   - Validates retrieval quality
   - Filters low-quality chunks
   - Ensures minimum context quality

2. **Reasoning Agent**
   - Interprets query dalam konteks SPBE
   - Identifies relevant pasal/ayat
   - Connects multiple regulations
   - Generates reasoning summary

3. **LLM Generation**
   - Generates answer dengan context
   - Applies anti-hallucination rules
   - Ensures proper citations
   - Multi-document synthesis

4. **Judge Agent**
   - Verifies answer vs sources
   - Detects hallucinations
   - Validates citations
   - Provides quality score
   - **Triggers refinement loop if needed**

5. **Evaluator Agent**
   - Checks SPBE consistency
   - Validates format compliance
   - Assesses structure quality
   - Provides final score

## 📊 Quality Gates & Decision Points

Sistem memiliki beberapa **quality gates** yang menentukan alur eksekusi:

### Gate 1: Retrieval Quality

```python
# Di Retriever Agent (conceptual)
if avg_score < 0.4:
    logger.warning("Poor retrieval quality")
    # Still proceed but may need refinement

if top_chunk_score < 0.6 and high_quality_chunks < 2:
    # May trigger additional retrieval
```

### Gate 2: Context Quality Validation

```python
# Before LLM Generation
top_chunk_score = get_score_from_chunk(chunks[0])
high_quality_chunks = [c for c in chunks if score >= 0.5]

if len(high_quality_chunks) < 2 and top_chunk_score < 0.6:
    logger.warning("Insufficient high-quality context")
    # May need refinement, but proceed anyway
```

### Gate 3: Judge Agent Quality Check

```python
# In Judge Agent
if judgment_score < 70:
    # Trigger iterative refinement
    generate_enhanced_query()
    additional_retrieval()
    re_run_pipeline()
```

### Gate 4: Final Evaluation

```python
# In Evaluator Agent
final_score = (
    spbe_consistency * 0.4 +
    format_compliance * 0.3 +
    structure_quality * 0.3
)

if final_score < 60:
    overall_quality = "poor"
    # May require manual review
```

## 🔀 Adaptive Behavior

Sistem memiliki **adaptive behavior** berdasarkan:

### 1. Query Complexity

- **Simple Query**: Direct path, no refinement
- **Complex Query**: May trigger refinement loop

### 2. Intent Type

- **Definition Intent**: Lower threshold, prioritize definition chunks
- **Regulatory Intent**: Aggressive document-specific retrieval
- **Factual Intent**: Higher top_k, strict citation requirements

### 3. Document Mention Detection

- **With Document Mention**: Aggressive retrieval from mentioned document
- **Without Document Mention**: Standard hybrid search

### 4. Pasal/Ayat Mention

- **With Pasal/Ayat**: Explicit metadata filtering, maximum priority
- **Without Pasal/Ayat**: Semantic search only

## 🔄 Feedback Loops

### Loop 1: Retrieval → Quality Check → Enhanced Retrieval

```
Initial Retrieval → Quality Check → Insufficient?
                                        │
                                        ├─→ Enhanced Query
                                        │   Additional Retrieval
                                        │   Re-quality Check
```

### Loop 2: Generation → Judge → Refinement → Re-generation

```
LLM Generation → Judge Evaluation → Quality Insufficient?
                                              │
                                              ├─→ Enhanced Query
                                              │   Additional Retrieval
                                              │   Re-reasoning
                                              │   Re-generation
                                              │   Re-judge
```

### Loop 3: Cross-Reference Resolution

```
Chunk Analysis → Reference Detection → Reference Resolution
                                                    │
                                                    ├─→ New Chunks
                                                    │   Enhanced Context
                                                    │   Re-analysis
```

## 📈 Data Flow

### Input Flow

```
User Query
    │
    ├─→ Guardrails Check
    ├─→ Question Classification
    ├─→ Query Expansion
    └─→ Document Extraction
```

### Parallel Retrieval Flow

```
Expanded Query
    │
    ├─→ Vector Search (ChromaDB)
    ├─→ BM25 Search (Corpus)
    └─→ Document-Specific Search (if mentioned)
         │
         └─→ Fusion (RRF) → Reranker → Enhanced Chunks
```

### Agent Flow

```
Enhanced Chunks
    │
    ├─→ Reasoning Agent → Reasoning Summary
    │                      │
    │                      └─→ LLM Generation → Answer
    │                                            │
    └─→ Judge Agent ←───────────────────────────┘
         │
         ├─→ Quality OK? → Evaluator Agent → Final Score
         │
         └─→ Quality Poor? → Enhanced Query → Loop Back
```

### Output Flow

```
Final Score + Answer
    │
    ├─→ Confidence Calculation
    ├─→ Output Guardrails
    └─→ Response Formatting → User Response
```

## 🎯 Key Design Principles

### 1. Non-Linearity

- Pipeline tidak selalu sequential
- Multiple decision points
- Feedback loops untuk refinement
- Adaptive execution paths

### 2. Quality-Driven

- Multiple quality gates
- Iterative refinement jika quality tidak memadai
- Early termination jika quality sudah baik

### 3. Multi-Modal Retrieval

- Vector search untuk semantic matching
- BM25 untuk keyword matching
- Document-specific untuk mentioned documents
- Cross-reference resolution untuk contextual links

### 4. Agent Specialization

- Setiap agent memiliki responsibility jelas
- Agents dapat trigger refinement loops
- Agents saling berkoordinasi dengan data flow

### 5. Observability

- Logging di setiap decision point
- Metrics untuk setiap phase
- Trace untuk debugging
- Performance monitoring

## 🚀 Performance Characteristics

### Typical Flow (Quality Sufficient)

```
Pre-Retrieval: ~50ms
Multi-Path Retrieval: ~200ms
Reranking: ~100ms
Cross-Reference: ~50ms
Context Enhancement: ~30ms
Reasoning Agent: ~800ms
LLM Generation: ~2000ms
Judge Agent: ~600ms
Evaluator Agent: ~600ms
Total: ~4.4 seconds
```

### Iterative Flow (Requires Refinement)

```
Initial Pass: ~4.4 seconds
Quality Check: Score < 70
Enhanced Query Generation: ~100ms
Additional Retrieval: ~150ms
Re-reasoning: ~800ms
Re-generation: ~2000ms
Re-judge: ~600ms
Total: ~8.0 seconds
```

## 📝 Summary

Sistem menggunakan arsitektur **non-linear hybrid adaptive RAG** dengan:

- ✅ **Multi-path parallel retrieval** (Vector, BM25, Document-specific)
- ✅ **Agentic reasoning pipeline** dengan 4 specialized agents
- ✅ **Iterative refinement loops** untuk quality improvement
- ✅ **Quality gates** di multiple decision points
- ✅ **Adaptive behavior** berdasarkan query complexity dan intent
- ✅ **Cross-reference resolution** untuk contextual understanding
- ✅ **Multiple feedback mechanisms** untuk continuous improvement

Arsitektur ini memungkinkan sistem untuk:
- Menangani queries dengan kompleksitas bervariasi
- Memastikan quality melalui multiple validation layers
- Melakukan refinement otomatis jika quality tidak memadai
- Memberikan jawaban yang akurat dengan proper citations

---

**Next**: [Proses RAG dan Chat User](./02_PROSES_RAG_DAN_CHAT.md)  
**Previous**: [Overview Sistem](./00_OVERVIEW_SISTEM.md)

