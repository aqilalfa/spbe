# Kebutuhan Perangkat Lunak - YeLLMe SPBE Knowledge Assistant

**Versi Sistem:** 2.0.0  
**Tanggal:** November 2025  

---

## Infrastruktur & Runtime

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| Python | Backend runtime environment | Python 3.9+ (direkomendasikan 3.11.x) |
| Node.js | Frontend build & runtime | Node.js 16+ (direkomendasikan 20.x LTS) |
| npm | Frontend dependency management | npm 8.x+ |
| pip | Python package manager | pip 21.x+ |
| Git | Version control system | Git 2.30+ |
| Uvicorn | ASGI web server untuk FastAPI | Uvicorn 0.24.0 |

---

## Backend Dependencies (Python)

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| FastAPI | Web framework utama untuk REST API | FastAPI 0.104.1 |
| Pydantic | Data validation & settings management | Pydantic 2.5.0 |
| Motor | Async MongoDB driver | Motor 3.3.2 |
| PyMongo | MongoDB Python driver | PyMongo 4.6.0 |
| Redis | Session & cache storage client | Redis 5.0.1 |
| ChromaDB | Vector database untuk embeddings | ChromaDB 0.5.23 |
| python-jose | JWT token generation & validation | python-jose[cryptography] 3.3.0 |
| passlib | Password hashing dengan bcrypt | passlib[bcrypt] 1.7.4 |
| bcrypt | Bcrypt hashing algorithm | bcrypt 4.1.1 |
| LangChain | LLM orchestration framework | LangChain 0.1.0 |
| Groq | Groq API client (Llama 3.3 70B) | groq 0.4.2 |
| OpenAI | OpenAI API support | openai 1.12.0 |
| sentence-transformers | Embedding models (all-MiniLM-L6-v2) | sentence-transformers 3.0.0 |
| transformers | HuggingFace transformers library | transformers 4.36.2 |
| torch | PyTorch deep learning framework | torch 2.1.1 |
| pypdf | PDF text extraction | pypdf 3.17.1 |
| python-docx | Word document processing | python-docx 1.1.0 |
| beautifulsoup4 | HTML parsing | beautifulsoup4 4.12.2 |
| lxml | XML/HTML processing | lxml 4.9.3 |
| unstructured | Multi-format document extraction | unstructured 0.11.2 |
| markdown | Markdown to HTML conversion | markdown 3.5.1 |
| rank-bm25 | BM25 keyword search algorithm | rank-bm25 0.2.2 |
| httpx | Async HTTP client | httpx 0.27.2 |
| python-dotenv | Environment variable management | python-dotenv 1.0.0 |
| prometheus-client | Metrics & monitoring | prometheus-client 0.19.0 |
| psutil | System resource monitoring | psutil 5.9.6 |

---

## Frontend Dependencies (Node.js)

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| Vue.js | Progressive JavaScript framework | Vue 3.5.21 |
| Vue Router | Official router untuk Vue.js | vue-router 4.6.3 |
| Pinia | State management (Vuex successor) | pinia 3.0.3 |
| Axios | Promise-based HTTP client | axios 1.12.2 |
| Chart.js | Data visualization charts | chart.js 4.5.1 |
| vue-chartjs | Vue wrapper untuk Chart.js | vue-chartjs 5.3.2 |
| vue-toastification | Toast notifications | vue-toastification 2.0.0-rc.5 |
| marked | Markdown parser & compiler | marked 16.4.1 |
| Vite | Frontend build tool & dev server | vite 7.1.5 |
| Express | Production web server | express 5.1.0 |
| compression | Gzip compression middleware | compression 1.8.1 |

---

## Database & Storage Services

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| MongoDB | Document database utama untuk users, conversations, documents | MongoDB 5.0+ (port 27017) |
| Redis | Caching dan queue untuk proses internal | Redis 6.0+ (port 6379) |
| ChromaDB | Vector database untuk embeddings & semantic search | ChromaDB 0.5.x (port 8001) |

---

## AI/ML Models & APIs

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| all-MiniLM-L6-v2 | Text embedding model (384-dim) | ~80 MB (auto-download) |
| Llama 3.3 70B Versatile | LLM untuk chat completion via Groq API | API (14,400 req/day free tier) |
| ms-marco-MiniLM-L-6-v2 | CrossEncoder reranking (optional) | ~80 MB (optional) |
| Groq API Key | API key untuk akses Groq Cloud LLM | Gratis (https://console.groq.com) |

---

## Container & Orchestration (Optional)

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| Docker Engine | Platform untuk menjalankan aplikasi dalam bentuk container | Docker version 24.x+ |
| Docker Compose | Orkestrasi multi-container (plugin docker compose atau binary) | Docker Compose version 2.x+ |
| Kubernetes | Production container orchestration (optional) | Kubernetes 1.28+ |

---

## Development Tools

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| VS Code | Primary IDE untuk development | Latest (extensions: Python, Vue, ESLint) |
| PyCharm | Alternative Python IDE | Latest Professional/Community |
| pytest | Python unit testing framework | pytest 7.4.3 |
| pytest-asyncio | Async test support | pytest-asyncio 0.21.1 |
| black | Python code formatter | black 23.11.0 |
| flake8 | Python linting & style checker | flake8 6.1.0 |
| mypy | Python static type checker | mypy 1.7.1 |
| Postman | API testing tool | Latest |
| MongoDB Compass | MongoDB GUI client | Latest |
| RedisInsight | Redis GUI client | Latest |

---

## Production Deployment

| Perangkat Lunak | Deskripsi | Versi / Catatan |
|-----------------|-----------|-----------------|
| Ubuntu Server | Production OS (recommended) | Ubuntu 22.04 LTS |
| Nginx | Reverse proxy & load balancer | Latest stable |
| Let's Encrypt | Free SSL certificates | Via Certbot |
| Prometheus | Metrics collection | Latest |
| Grafana | Metrics visualization dashboard | Latest |

---

## System Requirements

| Komponen | Minimum | Direkomendasikan |
|----------|---------|------------------|
| CPU | 4 cores | 8 cores |
| RAM | 8 GB | 16 GB |
| Storage | 50 GB SSD | 200 GB SSD |
| Network | 100 Mbps | 1 Gbps |
| OS | Ubuntu 20.04+ / Windows 10+ / macOS 12+ | Ubuntu 22.04 LTS |

---

## Network Ports

| Port | Service | Akses |
|------|---------|-------|
| 5173 | Frontend (dev) | Public |
| 3000 | Frontend (prod) | Public |
| 8000 | Backend API | Public |
| 27017 | MongoDB | Internal only |
| 6379 | Redis | Internal only |
| 8001 | ChromaDB | Internal only |

---

**Last Updated:** November 12, 2025  
**Document Version:** 1.0  
**System Version:** 2.0.0
