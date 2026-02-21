# Document Upload Sequence Diagram
┌──────┐ ┌─────────────┐ ┌────────────┐ ┌─────────┐ ┌──────────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──┬───┘ └──────┬──────┘ └─────┬──────┘ └────┬────┘ └────┬─────┘
│ │ │ │ │
│ POST /documents │ │ │ │
│ [multipart file] │ │ │ │
│────────────────────>│ │ │ │
│ │ │ │ │
│ │ Validate File │ │ │
│ │──────────┐ │ │ │
│ │ │ │ │ │
│ │<─────────┘ │ │ │
│ │ │ │ │
│ │ Save to Storage │ │ │
│ │──────────┐ │ │ │
│ │ │ │ │ │
│ │<─────────┘ │ │ │
│ │ │ │ │
│ │ Create Document Record│ │ │
│ │──────────────────────────────────────────────────────────────────>│
│ │ │ │ │
│ 202 Accepted │ │ │ │
│<────────────────────│ │ │ │
│ {id, status:PENDING}│ │ │ │
│ │ │ │ │
│ │ [ASYNC] Process Doc │ │ │
│ │──────────────────────>│ │ │
│ │ │ │ │
│ │ │ Extract Text │ │
│ │ │─────────┐ │ │
│ │ │ │ │ │
│ │ │<────────┘ │ │
│ │ │ │ │
│ │ │ Chunk Text │ │
│ │ │─────────┐ │ │
│ │ │ │ │ │
│ │ │<────────┘ │ │
│ │ │ │ │
│ │ │ Generate Embeddings │ │
│ │ │─────────┐ │ │
│ │ │ │ │ │
│ │ │<────────┘ │ │
│ │ │ │ │
│ │ │ Store Vectors │ │
│ │ │─────────────────────>│ │
│ │ │ │ │
│ │ │ Success │ │
│ │ │<─────────────────────│ │
│ │ │ │ │
│ │ │ Update Status │ │
│ │ │──────────────────────────────────────────>│
│ │ │ │ │
┌──┴───┐ ┌──────┴──────┐ ┌─────┴──────┐ ┌────┴────┐ ┌────┴─────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──────┘ └─────────────┘ └────────────┘ └─────────┘ └──────────┘


## Processing Details

### 1. File Validation
- Check file size (max 50MB)
- Validate file type (PDF, DOCX, TXT, etc.)
- Calculate content hash for deduplication

### 2. Text Extraction
- PDF: pypdf library
- DOCX: python-docx library
- HTML: BeautifulSoup + html2text
- TXT/MD: Direct read with encoding detection

### 3. Text Chunking
- Chunk size: 512 tokens (configurable)
- Overlap: 50 tokens
- Sentence-aware splitting

### 4. Embedding Generation
- Model: all-MiniLM-L6-v2
- Dimension: 384
- Batch processing for efficiency

### 5. Vector Storage
- Collection: documents
- Metadata: document_id, chunk_index, source
- Index: HNSW with cosine similarity