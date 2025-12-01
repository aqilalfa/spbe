# SPBE Knowledge Assistant

**Version:** 2.0.0  
**Product Owner:** Pusdatik BSSN / Kementerian Komunikasi dan Informatika RI  
**Development Partner:** YesSir Technology (PT Imperium Singa Bijaksana)

## 📋 Overview

**SPBE Knowledge Assistant** (Asisten Regulasi Sistem Pemerintahan Berbasis Elektronik Indonesia) adalah platform GenAI Knowledge Management yang komprehensif untuk regulasi SPBE di Indonesia. Sistem ini menggunakan advanced RAG (Retrieval-Augmented Generation) pipeline dengan anti-hallucination features untuk menjawab pertanyaan tentang peraturan pemerintahan digital dengan akurat dan ber-sitasi.

### Supported Document Types (All Regulation Levels)

The system intelligently detects and processes **all levels** of Indonesian SPBE regulations:

| Document Type | Pattern | Example | Priority |
|--------------|---------|---------|----------|
| **UU** | Undang-Undang | UU Nomor 19 Tahun 2016 tentang ITE | ⭐ Highest |
| **PERPRES** | Peraturan Presiden | Perpres Nomor 95 Tahun 2018 tentang SPBE | ⭐ Highest |
| **PP** | Peraturan Pemerintah | PP Nomor 71 Tahun 2019 tentang PSE | High |
| **PERMEN** | Peraturan Menteri | Permen Kominfo Nomor 5 Tahun 2020 | High |
| **PERMENPAN RB** | Peraturan Menpan RB | Permenpan RB Nomor 59 Tahun 2020 tentang Arsitektur SPBE | ⭐ Highest |
| **SE** | Surat Edaran | SE Menpan RB Nomor 13 Tahun 2021 | Medium |
| **PERDA** | Peraturan Daerah | Perda Provinsi/Kabupaten/Kota | Medium |
| **KEPMEN** | Keputusan Menteri | Kepmen Kominfo Nomor XX Tahun YYYY | Medium |

The system automatically extracts:
- Document type and classification (8 types)
- Document number and year
- Hierarchical structure (BAB, Bagian, Pasal, Ayat)
- Legal context and metadata
- Regulation interconnections and relationships

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Frontend Layer                       │
│                      (Vue.js 3)                         │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────┐
│                   API Gateway Layer                      │
│            (FastAPI + WebSocket Support)                 │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────────────┐
│                  Orchestrator Layer                      │
│        (Manages lifecycle and routing)                   │
└─────┬─────────┬──────────┬──────────┬──────────────────┘
      │         │          │          │
┌─────┴───┐ ┌──┴────┐ ┌───┴────┐ ┌──┴──────────┐
│  Core   │ │Config │ │ Model  │ │ Data Source │
│   RAG   │ │Service│ │Registry│ │  Registry   │
│ Service │ │       │ │        │ │             │
└─────────┘ └───────┘ └────────┘ └─────────────┘
      │         │          │          │
┌─────┴─────────┴──────────┴──────────┴──────────┐
│           Data Persistence Layer                │
│  MongoDB | ChromaDB | Redis                     │
└─────────────────────────────────────────────────┘
```

## ⭐ Key Features

### 1. Advanced RAG Pipeline
- **Hybrid Search**: Combines BM25 (keyword) + Vector (semantic) search
- **CrossEncoder Reranking**: Improves relevance and precision
- **Guardrails**: Two-layer input/output validation for safety
- **Chain-of-Thought**: Structured reasoning for better answers
- **Agentic Coordination (2025 upgrade)**: Optional LLM-driven planner + multi-agent orchestrator that can re-plan and verify sebelum menjawab (toggle via `USE_AGENTIC_PIPELINE`).

### 2. Anti-Hallucination Architecture
- ✅ **Strict Citation Requirements**: All factual statements must cite source
- ✅ **Confidence Scoring**: Penalty for missing citations (15%)
- ✅ **Explicit "Not Found"**: Never invents information
- ✅ **Out-of-Scope Refusal**: Politely declines non-SPBE questions
- ✅ **Comprehensive Testing**: 21 anti-hallucination tests

### 3. SPBE-Specific Features
- 📋 **Regulation Interconnection**: Maps relationships between regulations
- ⏱️ **Regulation Timeline**: Tracks changes and evolution
- ✅ **Compliance Checker**: Validates institutional SPBE requirements
- 🔗 **Multi-Level Support**: All regulation types (UU → Perpres → PP → Permen → SE → Perda)

### 4. User Experience
- 🎨 Modern, responsive Vue 3 interface
- 💬 Real-time chat with streaming responses
- 📄 Document upload with chunk editor
- 📊 Dashboard with system health monitoring
- 🔒 Secure authentication & authorization

## 🚀 Quick Start

### Prerequisites

- Python 3.9+ 
- Node.js 16+ and npm
- MongoDB (local or Atlas)
- Git (optional)

### Installation

**Option 1: Quick Setup (Recommended)**

```bash
# 1. Setup backend
cd backend
python -m venv ..\venv
..\venv\Scripts\Activate.ps1  # Windows PowerShell
pip install -r requirements.txt

# 2. Setup frontend
cd ..\frontend
npm install

# 3. Prepare SPBE documents (place in uploads/spbe_core/)
# - Perpres_95_2018_SPBE.pdf
# - Permenpan_RB_59_2020_Arsitektur_SPBE.pdf
# - PP_71_2019_PSE.pdf
# - UU_19_2016_ITE.pdf

# 4. Reset database & upload documents
cd ..\backend
python -m scripts.reset_for_spbe --confirm --upload-docs
```

**Option 2: Step-by-Step Guide**

See **`PANDUAN_INSTALASI_DAN_MENJALANKAN.md`** for detailed instructions.

### Running the Application

**Terminal 1 (Backend)**:
```bash
cd backend
..\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 5000
```

**Terminal 2 (Frontend)**:
```bash
cd frontend
npm run serve
```

**Access**:
- Frontend: http://localhost:5173
- Backend API: http://localhost:5000
- API Docs: http://localhost:5000/api/docs

## 📚 Documentation

### API Documentation (when running)
- **Swagger UI**: http://localhost:5000/api/docs
- **ReDoc**: http://localhost:5000/api/redoc
- **Health Check**: http://localhost:5000/api/health
- **SPBE Features Health**: http://localhost:5000/api/v1/spbe/health

### Guides & Documentation
- 📖 **Full Installation Guide**: `PANDUAN_INSTALASI_DAN_MENJALANKAN.md`
- ⚡ **Quick Start**: `QUICK_START.md`
- ✅ **Deployment Checklist**: `CHECKLIST_DEPLOYMENT.md`
- 🎉 **Test Results**: `HASIL_UJI_COBA_SPBE.md`
- 📋 **SPBE Transformation**: `SPBE_TRANSFORMATION_COMPLETE.md`
- 🔧 **API & Tools**: `SPBE_API_AND_TOOLS_IMPLEMENTATION.md`

## 🗂️ Project Structure

```
yellme/
├── backend/                    # Backend application
│   ├── app/
│   │   ├── api/               # API routes
│   │   ├── core/              # Core functionality
│   │   ├── models/            # Database models
│   │   ├── services/          # Business logic
│   │   ├── utils/             # Utilities
│   │   ├── config.py          # Configuration
│   │   ├── database.py        # Database connection
│   │   └── main.py            # Application entry
│   ├── requirements.txt       # Python dependencies
│   ├── Dockerfile            # Docker configuration
│   └── .env.example          # Environment template
├── frontend/                  # Frontend (coming soon)
├── docker-compose.yml        # Docker orchestration
├── .gitignore
└── README.md
```

## 🔧 Configuration

Key configuration options in `.env`:

```env
# Security
SECRET_KEY=your-secret-key-change-this
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Database
MONGODB_URL=mongodb://localhost:27017
REDIS_URL=redis://localhost:6379

# ChromaDB
CHROMA_HOST=localhost
CHROMA_PORT=8001

# LLM
LLM_DEFAULT_MODEL=llama-2-7b-chat
LLM_MAX_TOKENS=2048
```

## 🧪 Testing

```bash
cd backend
pytest
```

## 📝 Development Status

### ✅ Completed - Version 2.0.0 (SPBE Transformation)
- [x] **Phase 1**: Domain knowledge updated (8 regulation types)
- [x] **Phase 2**: System prompts & anti-hallucination enhanced
- [x] **Phase 3**: UI rebranded to SPBE
- [x] **Phase 4**: SPBE features (interconnection, timeline, compliance)
- [x] **Phase 5**: API endpoints (16 new SPBE endpoints)
- [x] **Phase 6**: Database tools & comprehensive testing

### ✅ Core Modules (All Complete)
- [x] Authentication & Authorization (JWT + refresh tokens)
- [x] Dashboard (real-time stats + system health)
- [x] Vector Database (ChromaDB with hybrid search)
- [x] Advanced RAG System (guardrails + reranker + CoT)
- [x] Chat Interface (streaming + source attribution)
- [x] Document Management (upload + chunk editor)
- [x] Model Registry (Groq + local LLM support)
- [x] Logging & Monitoring (comprehensive logging)
- [x] Frontend (Vue 3 + responsive UI)

## 🤝 Contributing

1. Follow PEP 8 style guide
2. Write tests for new features
3. Update documentation
4. Create pull requests

## 📄 License

Proprietary - BSSN & YesSir Technology

## 👥 Team

- **Product Owner:** Pusdatik BSSN
- **Development Partner:** YesSir Technology (PT Imperium Singa Bijaksana)

## 📞 Support

For issues and questions, contact the development team.

---

**Note:** This is a secure government system. Unauthorized access is prohibited.
