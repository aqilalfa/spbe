# Sistem Agentic dan Agents

Dokumen ini menjelaskan sistem agentic dan keempat agents yang digunakan dalam pipeline.

## 📋 Overview

Sistem menggunakan **4-agent modular pipeline** yang bekerja secara sequential untuk memastikan akurasi, validitas, dan konsistensi jawaban.

## 🏗️ Arsitektur Agentic Pipeline

```
┌─────────────────────────────────────────────────────┐
│           Simplified 4-Agent Pipeline                │
│  (Menggantikan complex agentic orchestrator)        │
└─────────────────────────────────────────────────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   Retriever Agent     │
        │  (RAG Service)        │
        │  - Retrieval complete │
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   Reasoning Agent      │
        │  - Interpret context  │
        │  - Connect to pasal/   │
        │    ayat               │
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   LLM Generation       │
        │  (Groq API)           │
        │  - Generate answer     │
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   Judge Agent         │
        │  - Verify vs sources   │
        │  - Check hallucination│
        └───────────┬───────────┘
                    │
                    ▼
        ┌───────────────────────┐
        │   Evaluator Agent     │
        │  - Check SPBE standard │
        │  - Final evaluation   │
        └───────────┬───────────┘
                    │
                    ▼
              [Final Response]
```

## 🤖 4 Core Agents

### 1. Retriever Agent

**Location**: `backend/app/agents/retriever_agent.py` (konseptual)

**Status**: Retrieval dilakukan oleh RAG Service, bukan agent terpisah

**Responsibilities**:
- Document retrieval dari ChromaDB
- Hybrid search (BM25 + Vector)
- Document-specific retrieval
- Pasal/ayat explicit retrieval

**Output**: List of chunks dengan metadata

---

### 2. Reasoning Agent

**Location**: `backend/app/agents/reasoning_agent.py`

**Purpose**: Menafsirkan konteks pertanyaan dan menghubungkannya dengan pasal, ayat, atau regulasi terkait

#### Responsibilities

1. **Interpretasi Query**
   - Memahami intent pertanyaan dalam konteks SPBE
   - Identifikasi aspek regulasi yang relevan

2. **Identifikasi Pasal/Ayat Relevan**
   - Ekstrak pasal/ayat dari chunks
   - Prioritize pasal/ayat yang paling relevan dengan query

3. **Koneksi Antar Regulasi**
   - Identifikasi hubungan antar dokumen
   - Link related regulations

4. **Generate Reasoning Summary**
   - Ringkasan reasoning yang menjelaskan interpretasi dan koneksi

#### Input
```python
{
    "query": "User query",
    "chunks": [
        {
            "text": "...",
            "metadata": {
                "pasal": "Pasal 5",
                "ayat": "(1)",
                "document_type": "PERATURAN MENTERI",
                ...
            }
        }
    ]
}
```

#### Output
```python
{
    "reasoning": "Interpretasi dan koneksi pasal/ayat...",
    "relevant_articles": ["Pasal 5", "Pasal 10"],
    "connections": "Koneksi antar regulasi...",
    "interpretation": "Interpretasi query dalam konteks SPBE..."
}
```

#### Implementation

**System Prompt**:
```
Anda adalah Reasoning Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. INTERPRETASI pertanyaan user dengan jelas
2. IDENTIFIKASI pasal/ayat yang RELEVAN dari dokumen yang ditemukan
3. HUBUNGKAN informasi dari berbagai dokumen jika ada koneksi
4. Berikan RINGKASAN reasoning yang menjelaskan bagaimana pasal/ayat terkait dengan pertanyaan
```

**Process**:
1. Build context dari chunks dengan focus pada pasal/ayat
2. Extract citations lengkap (document_type, number, pasal, ayat)
3. Format context dengan highlight pasal/ayat
4. LLM reasoning untuk interpretasi dan koneksi
5. Parse response untuk extract relevant articles

---

### 3. Judge Agent

**Location**: `backend/app/agents/judge_agent.py`

**Purpose**: Melakukan verifikasi terhadap hasil reasoning untuk memastikan bahwa argumen yang dihasilkan selaras dengan sumber hukum yang valid

#### Responsibilities

1. **Verifikasi Keselarasan**
   - Check apakah jawaban selaras dengan sumber hukum
   - Verify semua pernyataan faktual memiliki dasar hukum

2. **Hallucination Detection**
   - Deteksi informasi yang tidak ada di sumber
   - Flag halusinasi atau informasi yang dibuat-buat

3. **Citation Validation**
   - Verify semua citations valid
   - Check pasal/ayat references

4. **Scoring**
   - Score 0-100 berdasarkan:
     - Keselarasan dengan sumber (40%)
     - Tidak ada halusinasi (30%)
     - Dasar hukum jelas (30%)

#### Input
```python
{
    "query": "User query",
    "answer": "Generated answer text...",
    "chunks": [
        {
            "text": "...",
            "metadata": {...}
        }
    ]
}
```

#### Output
```python
{
    "is_valid": true/false,
    "score": 85,  # 0-100
    "issues": [
        "Missing citation for statement X",
        "Information Y not found in sources"
    ],
    "judgment": "Verification text explaining judgment...",
    "validity_breakdown": {
        "alignment_score": 90,
        "hallucination_score": 85,
        "citation_score": 80
    }
}
```

#### Implementation

**System Prompt**:
```
Anda adalah Judge Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. VERIFIKASI apakah jawaban SELARAS dengan sumber hukum yang tersedia
2. CEK apakah ada HALUSINASI (informasi yang tidak ada di sumber)
3. PASTIKAN semua pernyataan faktual memiliki DASAR HUKUM yang jelas
4. BERIKAN score 0-100 berdasarkan validitas dan keselarasan dengan sumber
```

**Process**:
1. Build daftar sumber hukum dengan pasal/ayat dari chunks
2. Compare jawaban dengan sumber hukum
3. LLM verification untuk keselarasan dan halusinasi
4. Parse JSON response untuk extract scores dan issues
5. Generate judgment text

---

### 4. Evaluator Agent

**Location**: `backend/app/agents/evaluator_agent.py`

**Purpose**: Menilai konsistensi jawaban terhadap standar SPBE dan hasil validasi pakar hukum yang telah disimpan dalam sistem

#### Responsibilities

1. **Konsistensi dengan Standar SPBE**
   - Check apakah jawaban konsisten dengan Perpres 95/2018
   - Verify dengan Permenpan RB 59/2020 dan turunannya
   - Ensure alignment dengan arsitektur SPBE

2. **Format Peraturan Indonesia**
   - Verify format sitasi sesuai standar Indonesia
   - Check struktur jawaban sesuai peraturan Indonesia

3. **Kualitas Struktur**
   - Evaluate struktur dan organisasi jawaban
   - Check clarity dan completeness

4. **Final Scoring & Recommendations**
   - Final score 0-100
   - Recommendations untuk perbaikan

#### Input
```python
{
    "query": "User query",
    "answer": "Generated answer...",
    "reasoning": {
        "reasoning": "...",
        "relevant_articles": [...]
    },
    "judgment": {
        "is_valid": true,
        "score": 85,
        "issues": [...]
    }
}
```

#### Output
```python
{
    "final_score": 90,  # 0-100
    "consistency_score": 95,
    "spbe_compliance": true,
    "recommendations": [
        "Tambahkan referensi ke Perpres 95 untuk konteks lebih lengkap",
        "Perbaiki format sitasi untuk standar Indonesia"
    ],
    "overall_quality": "excellent",  # excellent/good/fair/poor
    "evaluation": "Evaluation text explaining assessment...",
    "breakdown": {
        "spbe_consistency": 95,
        "format_compliance": 90,
        "structure_quality": 85
    }
}
```

#### Implementation

**System Prompt**:
```
Anda adalah Evaluator Agent untuk sistem regulasi SPBE.
Tugas Anda:
1. EVALUASI konsistensi jawaban dengan STANDAR SPBE
2. PASTIKAN format dan struktur sesuai dengan PERATURAN INDONESIA
3. VERIFIKASI apakah jawaban mengikuti prinsip SPBE yang benar
4. BERIKAN rekomendasi perbaikan jika perlu
5. BERIKAN final score 0-100
```

**Standards Checked**:
- Perpres 95 Tahun 2018 tentang SPBE
- Permenpan RB 59 Tahun 2020 tentang Arsitektur SPBE
- Format sitasi standar Indonesia
- Konsistensi dengan arsitektur SPBE

**Process**:
1. Build evaluation prompt dengan SPBE standards
2. Include reasoning dan judgment results
3. LLM evaluation untuk konsistensi dan format
4. Parse JSON response untuk extract scores
5. Generate recommendations

---

## 🔄 Agent Coordination

### Sequential Execution Flow

1. **Retrieval** (RAG Service)
   - Retrieval dilakukan sebelum agents
   - Chunks disiapkan untuk agents

2. **Reasoning Agent**
   - Input: Query + Chunks
   - Output: Reasoning + Relevant Articles

3. **LLM Generation**
   - Input: Query + Chunks + Reasoning
   - Output: Generated Answer

4. **Judge Agent**
   - Input: Query + Answer + Chunks
   - Output: Validation + Score

5. **Evaluator Agent**
   - Input: Query + Answer + Reasoning + Judgment
   - Output: Final Evaluation + Score

### Data Flow Between Agents

```
Chunks ──┐
         ├──> Reasoning Agent ──> Reasoning
Query ───┘                      │
                                ├──> LLM Generation ──> Answer
Chunks ──┐                      │
         ├──> Judge Agent ──> Judgment
Answer ──┘                      │
                                │
Reasoning ─┐                    │
           ├──> Evaluator Agent ──> Evaluation
Judgment ──┘                    │
                                │
                          Final Response
```

## 🎯 Key Benefits

### 1. Modularity
- Setiap agent memiliki responsibility jelas
- Easy to maintain dan extend
- Independent testing

### 2. Quality Assurance
- Multiple validation layers
- Judge Agent: Source validation
- Evaluator Agent: Standard compliance

### 3. Interpretability
- Reasoning Agent: Explainable reasoning
- Judge Agent: Clear validation results
- Evaluator Agent: Transparent evaluation

### 4. Flexibility
- Agents dapat di-upgrade independently
- Easy to add new agents
- Configurable pipeline

## 📊 Agent Performance Tracking

Setiap agent mencatat:
- Execution count
- Success/failure rate
- Average execution time
- Total execution time

**Location**: `backend/app/agents/base_agent.py`

**Stats Format**:
```python
{
    "name": "Reasoning Agent",
    "total_executions": 150,
    "successful_executions": 148,
    "failed_executions": 2,
    "success_rate": 0.987,
    "average_time": 1.2,
    "total_time": 180.0
}
```

## 🔧 Configuration

### Agent Configuration

**Location**: `backend/app/config.py`

```python
# Agentic pipeline disabled (using simple 4-agent)
USE_AGENTIC_PIPELINE: bool = False
```

### Agent Models

- **Reasoning Agent**: llama-3.3-70b-versatile (via LLM Service)
- **Judge Agent**: llama-3.3-70b-versatile (via LLM Service)
- **Evaluator Agent**: llama-3.3-70b-versatile (via LLM Service)

## 🚀 Future Enhancements

1. **Parallel Agent Execution**: Execute independent agents in parallel
2. **Agent Learning**: Agents learn from corrections
3. **Dynamic Agent Selection**: Select agents based on query type
4. **Agent Chaining**: More complex agent workflows
5. **Agent Monitoring Dashboard**: Real-time agent performance

---

**Next**: [Services Detail](./04_SERVICES_DETAIL.md)  
**Previous**: [Proses RAG dan Chat User](./02_PROSES_RAG_DAN_CHAT.md)

