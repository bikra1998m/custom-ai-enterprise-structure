# System Design

## Architecture Overview
┌─────────────────────────────────────────────────────────────────────────────┐
│ CUSTOM AI SYSTEM │
├─────────────────────────────────────────────────────────────────────────────┤
│ │
│ ┌──────────┐ ┌─────────────────────────────────────────────────────┐ │
│ │ Client │────▶│ NGINX │ │
│ │ (Web/ │ │ (Reverse Proxy) │ │
│ │ API) │ │ - Load Balancing │ │
│ └──────────┘ │ - SSL Termination │ │
│ │ - Rate Limiting │ │
│ └─────────────────┬───────────────────────────────────┘ │
│ │ │
│ ┌─────────────────┴───────────────────────────────────┐ │
│ │ │ │
│ ┌────────▼────────┐ ┌───────────────────┐ │ │
│ │ SPRING BOOT │ │ PYTHON AI │ │ │
│ │ SERVICE │◀──────────────────▶│ SERVICE │ │ │
│ │ │ REST/gRPC │ │ │ │
│ │ - Authentication│ │ - Embeddings │ │ │
│ │ - Authorization │ │ - Vector Search │ │ │
│ │ - API Gateway │ │ - Doc Processing │ │ │
│ │ - Doc Upload │ │ - Web Crawling │ │ │
│ │ - Job Mgmt │ │ - LLM Integration │ │ │
│ └────────┬────────┘ └─────────┬─────────┘ │ │
│ │ │ │ │
│ ┌────────┴───────────────────────────────────────┴─────────┐ │ │
│ │ DATA LAYER │ │ │
│ │ │ │ │
│ │ ┌─────────────┐ ┌─────────────┐ ┌─────────────────┐ │ │ │
│ │ │ PostgreSQL │ │ Redis │ │ ChromaDB │ │ │ │
│ │ │ │ │ │ │ │ │ │ │
│ │ │ - Users │ │ - Cache │ │ - Embeddings │ │ │ │
│ │ │ - Documents │ │ - Sessions │ │ - Vector Search │ │ │ │
│ │ │ - Jobs │ │ - Rate Limit│ │ - Similarity │ │ │ │
│ │ │ - History │ │ │ │ │ │ │ │
│ │ └─────────────┘ └─────────────┘ └─────────────────┘ │ │ │
│ └───────────────────────────────────────────────────────────┘ │ │
│ │ │
│ ┌───────────────────────────────────────────────────────────┐ │ │
│ │ STORAGE LAYER │ │ │
│ │ │ │ │
│ │ ┌─────────────┐ ┌─────────────┐ ┌─────────────────┐ │ │ │
│ │ │ Documents │ │ Embeddings │ │ Trained Models │ │ │ │
│ │ │ (Files) │ │ (Vectors) │ │ (Weights) │ │ │ │
│ │ └─────────────┘ └─────────────┘ └─────────────────┘ │ │ │
│ └───────────────────────────────────────────────────────────┘ │ │
│ │
└──────────────────────────────────────────────────────────────────────────────┘

## Component Details

### 1. Spring Boot Service
- **Role**: API Gateway, Business Logic, Authentication
- **Port**: 8080
- **Memory**: 512MB max
- **Responsibilities**:
    - User authentication and authorization (JWT)
    - Document upload and management
    - Training job orchestration
    - Chat session management
    - Audit logging

### 2. Python AI Service
- **Role**: AI/ML Processing
- **Port**: 8000
- **Memory**: 2GB max
- **Responsibilities**:
    - Text embedding generation
    - Vector similarity search
    - Document text extraction
    - Web page crawling
    - LLM response generation

### 3. PostgreSQL
- **Role**: Primary Database
- **Port**: 5432
- **Memory**: 256MB max
- **Data**: Users, Documents, Jobs, Chat History

### 4. Redis
- **Role**: Caching & Sessions
- **Port**: 6379
- **Memory**: 128MB max
- **Data**: Session cache, Rate limiting, Query cache

### 5. ChromaDB
- **Role**: Vector Database
- **Port**: 8001
- **Memory**: 512MB max
- **Data**: Document embeddings, Similarity indices

## Data Flow

### Document Processing Flow
User uploads document → Spring Boot
Spring Boot validates & stores file → PostgreSQL + Storage
Spring Boot sends to Python AI → Processing queue
Python AI extracts text → Document Processor
Python AI chunks text → Text Chunker
Python AI generates embeddings → Embedding Service
Python AI stores vectors → ChromaDB
Status updated → PostgreSQL


### Query Flow
User sends question → Spring Boot
Spring Boot authenticates → JWT validation
Spring Boot forwards to Python AI → REST call
Python AI embeds question → Embedding Service
Python AI searches vectors → ChromaDB
Python AI retrieves context → Top-K results
Python AI generates response → LLM Service
Response returned → User
text


## Memory Optimization (8GB RAM)

| Component | Allocated | Notes |
|-----------|-----------|-------|
| PostgreSQL | 256MB | Connection pooling |
| Redis | 128MB | LRU eviction |
| ChromaDB | 512MB | Disk-backed storage |
| Python AI | 2GB | Model loading |
| Spring Boot | 512MB | Heap optimization |
| Nginx | 64MB | Static config |
| OS/Buffer | ~4.5GB | System overhead |
| **Total** | **~8GB** | |