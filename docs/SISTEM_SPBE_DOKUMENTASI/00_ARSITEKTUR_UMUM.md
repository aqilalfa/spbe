# Arsitektur Umum Sistem SPBE Knowledge Assistant

## 📐 Overview Arsitektur

SPBE Knowledge Assistant adalah sistem RAG (Retrieval-Augmented Generation) yang dirancang untuk menjawab pertanyaan tentang regulasi SPBE di Indonesia. Sistem ini menggunakan arsitektur microservices dengan backend FastAPI dan frontend Vue.js 3.

## 🏗️ Arsitektur Layering

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend Layer                            │
│                  (Vue.js 3 + Vite)                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │   Chat   │  │Documents │  │ Dashboard │  │   Auth   │    │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘    │
└───────┼─────────────┼────────────┼────────────┼───────────┘
        │             │            │            │
        └─────────────┴────────────┴────────────┘
                        │
                        │ HTTP/REST API
                        ▼
┌─────────────────────────────────────────────────────────────┐
│                    API Gateway Layer                         │
│              (FastAPI + WebSocket Support)                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  CORS │ Rate Limiting │ Auth │ Request Logging      │   │
│  └─────────────────────────────────────────────────────┘   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │   Auth   │  │ Documents │  │   Chat   │  │   SPBE   │  │
│  │   API    │  │    API    │  │   API    │  │   API    │  │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘  │
└───────┼─────────────┼─────────────┼─────────────┼─────────┘
        │             │            │             │
        └─────────────┴────────────┴────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                  Business Logic Layer                        │
│              (Services + Agentic Pipeline)                   │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              RAG Service (Orchestrator)              │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │   │
│  │  │Document  │  │Embedding │  │   LLM    │          │   │
│  │  │ Service │  │ Service  │  │ Service  │          │   │
│  │  └────┬────┘  └────┬─────┘  └────┬─────┘          │   │
│  └───────┼────────────┼─────────────┼──────────────────┘   │
│          │            │             │                        │
│  ┌───────┴────────────┴────────────┴──────────┐           │
│  │          Agentic Pipeline (4 Agents)        │           │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  │           │
│  │  │Retriever │  │Reasoning │  │  Judge   │  │           │
│  │  │  Agent   │  │  Agent   │  │  Agent   │  │           │
│  │  └────┬─────┘  └────┬─────┘  └────┬─────┘  │           │
│  │       │             │             │         │           │
│  │       └─────────────┴─────────────┘         │           │
│  │                     │                       │           │
│  │              ┌──────┴──────┐                │           │
│  │              │  Evaluator  │                │           │
│  │              │    Agent     │                │           │
│  │              └──────────────┘                │           │
│  └─────────────────────────────────────────────────┘         │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐   │
│  │         Supporting Services                          │   │
│  │  ┌──────────────┐  ┌──────────────┐                 │   │
│  │  │ Hybrid Search│  │ Query Expander│                 │   │
│  │  │   Service    │  │   Service    │                 │   │
│  │  └──────────────┘  └──────────────┘                 │   │
│  │  ┌──────────────┐  ┌──────────────┐                 │   │
│  │  │  Reranker   │  │  Context      │                 │   │
│  │  │   Service   │  │  Enhancer     │                 │   │
│  │  └──────────────┘  └──────────────┘                 │   │
│  └─────────────────────────────────────────────────────┘   │
└───────────────────────────┬─────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│              Data Persistence Layer                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │   MongoDB    │  │   ChromaDB   │  │    Redis     │      │
│  │ (Metadata &  │  │  (Vectors &   │  │  (Cache &    │      │
│  │  User Data)  │  │   Chunks)     │  │  Sessions)   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 Komponen Utama

### 1. Frontend Layer
- **Framework**: Vue.js 3 dengan Composition API
- **Build Tool**: Vite
- **State Management**: Pinia stores
- **Routing**: Vue Router
- **Komponen Utama**:
  - `Chat.vue`: Interface chat dengan RAG
  - `DocumentsList.vue`: Manajemen dokumen
  - `UploadPreview.vue`: Preview dan edit chunks sebelum upload
  - `Dashboard.vue`: Dashboard utama

### 2. API Gateway Layer
- **Framework**: FastAPI
- **Middleware**:
  - CORS: Cross-origin resource sharing
  - Rate Limiting: Mencegah abuse
  - Authentication: JWT-based auth
  - Request Logging: Monitoring dan debugging
- **API Endpoints**:
  - `/api/v1/auth/*`: Authentication endpoints
  - `/api/v1/documents/*`: Document management
  - `/api/v1/chat/*`: Chat endpoints
  - `/api/v1/models/*`: Model management

### 3. Business Logic Layer

#### Core Services
- **RAG Service** (`rag_service.py`): Orchestrator utama untuk RAG pipeline
- **Document Service** (`document_service.py`): Manajemen dokumen, upload, search
- **Embedding Service** (`embedding_service.py`): Generate embeddings
- **LLM Service** (`llm_service.py`): Interface ke Groq API untuk LLM
- **Vector Service** (`vector_service.py`): Operasi vector database

#### Supporting Services
- **Hybrid Search Service** (`hybrid_search.py`): Kombinasi BM25 + Vector search
- **Query Expander** (`query_expander.py`): Expand query dengan synonyms
- **Question Classifier** (`question_classifier.py`): Classify intent
- **Context Enhancer** (`context_enhancer.py`): Enhance context dengan metadata
- **Reranker Service** (`reranker_service.py`): Re-rank results dengan CrossEncoder
- **Confidence Scorer** (`confidence_scorer.py`): Hitung confidence score
- **Guardrails Service** (`guardrails_service.py`): Input/output validation

#### Agentic Pipeline (4 Core Agents)
1. **Retriever Agent**: Retrieval sudah dilakukan oleh RAG Service, agent ini untuk koordinasi
2. **Reasoning Agent** (`reasoning_agent.py`): Interpretasi query dan koneksi ke pasal/ayat
3. **Judge Agent** (`judge_agent.py`): Verifikasi jawaban terhadap sumber hukum
4. **Evaluator Agent** (`evaluator_agent.py`): Evaluasi konsistensi dengan standar SPBE

### 4. Data Persistence Layer

#### MongoDB
- **Purpose**: Metadata, user data, conversations
- **Collections**:
  - `users`: User accounts
  - `documents`: Document metadata
  - `conversations`: Chat conversations
  - `messages`: Chat messages
  - `personal_documents`: User private documents

#### ChromaDB
- **Purpose**: Vector storage untuk semantic search
- **Collections**:
  - `spbe_regulations`: Main collection untuk dokumen SPBE
  - `personal_user_{user_id}`: Personal collections per user
- **Storage**: Persistent mode (local filesystem)

#### Redis (Optional)
- **Purpose**: Caching, rate limiting, sessions
- **Status**: Configured but optional

## 🔄 Data Flow

### Upload Flow
```
File Upload → Document Service → Text Extraction → 
Chunking → Embedding Generation → ChromaDB Storage → 
Metadata → MongoDB Storage
```

### Chat/RAG Flow
```
User Query → Chat Service → RAG Service → 
Query Expansion → Intent Classification → 
Hybrid Search (ChromaDB + BM25) → 
Reranking → Agentic Pipeline → 
LLM Generation → Response Formatting → 
Chat Service → User
```

## 🔐 Authentication & Authorization

- **JWT-based Authentication**: Access token + Refresh token
- **Role-based Access Control (RBAC)**:
  - Super Admin
  - Administrator
  - Analyst
  - Viewer
  - Developer

## 🌐 API Communication

- **Protocol**: HTTP/REST
- **Data Format**: JSON
- **Streaming**: Supported untuk chat responses
- **Error Handling**: Standardized error responses

## 📊 Technology Stack

### Backend
- **Framework**: FastAPI
- **Language**: Python 3.9+
- **Databases**: MongoDB (Motor async), ChromaDB (persistent)
- **LLM Provider**: Groq API (Llama 3.3 70B)
- **Embedding Model**: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
- **Reranker**: CrossEncoder (optional)

### Frontend
- **Framework**: Vue.js 3
- **Build Tool**: Vite
- **State Management**: Pinia
- **HTTP Client**: Axios (via api.js)

### Infrastructure
- **Container**: Docker (optional)
- **Process Manager**: Uvicorn (ASGI server)

## 🔗 Inter-Service Communication

1. **Synchronous**: Direct function calls (same process)
2. **Async**: Async/await for I/O operations
3. **Database**: Async drivers (Motor for MongoDB, ChromaDB client)

## 📝 Key Design Patterns

1. **Service Layer Pattern**: Business logic terpisah dari API layer
2. **Repository Pattern**: Database abstraksi
3. **Agent Pattern**: Modular agents untuk specialized tasks
4. **Strategy Pattern**: Swappable components (embedding models, LLM providers)
5. **Factory Pattern**: Service instantiation

## 🚀 Scalability Considerations

1. **Stateless Services**: API layer dapat di-scale horizontal
2. **Database Sharding**: MongoDB dapat di-shard jika diperlukan
3. **Vector DB**: ChromaDB supports distributed mode
4. **Caching**: Redis untuk frequent queries
5. **Async Processing**: Non-blocking I/O untuk throughput tinggi

---

**Next**: [Proses Upload Dokumen](./01_PROSES_UPLOAD_DOKUMEN.md)

