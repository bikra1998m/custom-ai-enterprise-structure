# Enterprise AI Knowledge Base (Sample Upload Document)

## 1. Purpose

This document is a sample knowledge base for testing document upload, embedding, retrieval, and chat response quality in the Custom AI platform.

## 2. What Is Artificial Intelligence?

Artificial Intelligence (AI) is the field of building computer systems that perform tasks normally requiring human intelligence, such as:

- understanding language
- recognizing patterns
- making decisions
- generating text or code

AI is a broad umbrella. Machine Learning (ML) is a subset of AI. Deep Learning is a subset of ML.

## 3. Core Terms

### 3.1 Machine Learning
Machine Learning is a method where models learn patterns from data instead of being explicitly programmed for every rule.

### 3.2 Deep Learning
Deep Learning uses multi-layer neural networks and large datasets for tasks like image analysis and language generation.

### 3.3 Large Language Model (LLM)
An LLM is a neural network trained on large text corpora to predict and generate language. LLMs can answer questions, summarize documents, and assist with writing.

### 3.4 Embeddings
Embeddings are numeric vector representations of text. Similar texts are stored close together in vector space, enabling semantic search.

### 3.5 Vector Database
A vector database stores embeddings and supports fast similarity search. In this project, ChromaDB is used for vector retrieval.

### 3.6 Retrieval-Augmented Generation (RAG)
RAG combines retrieval and generation:

1. Convert user query to embedding.
2. Retrieve relevant document chunks.
3. Build context from retrieved chunks.
4. Generate response using an LLM.

RAG improves factual grounding by using your own data.

## 4. System Components in This Project

### 4.1 Spring Boot Service

Responsibilities:

- API gateway and authentication
- business logic and orchestration
- metadata persistence in PostgreSQL
- chat history persistence

### 4.2 Python AI Service

Responsibilities:

- document parsing and chunking
- embedding generation
- vector operations (add/search/delete)
- chat generation based on retrieved context

### 4.3 PostgreSQL

Used for:

- users
- document metadata
- training jobs
- chat history

### 4.4 Redis

Used for:

- caching
- fast temporary access patterns

### 4.5 ChromaDB

Used for:

- vector storage
- semantic similarity queries

## 5. Document Processing Flow

When a document is uploaded:

1. File type is validated.
2. Content hash is computed.
3. Duplicate content is rejected.
4. File is saved to storage.
5. Metadata row is inserted in PostgreSQL.
6. Python service extracts text and creates chunks.
7. Chunks are embedded and saved to ChromaDB.
8. Document status changes from `PENDING` -> `PROCESSING` -> `COMPLETED`.

## 6. Chat Flow

When a chat request is sent:

1. User is authenticated via JWT.
2. Query embedding is generated.
3. Most relevant chunks are fetched from ChromaDB.
4. LLM receives prompt + retrieved context.
5. Response is returned with source references.
6. Chat history is stored in PostgreSQL.

## 7. Best Practices for Knowledge Documents

To improve answer quality:

- Use clear headings and short sections.
- Keep one idea per paragraph.
- Add domain-specific terms and definitions.
- Include factual FAQs and known procedures.
- Avoid noisy content and repeated boilerplate.
- Update documents when policies change.

## 8. Operational Guidance

### 8.1 Health Endpoints

- Spring Boot health: `/actuator/health`
- Python AI health: `/health`
- Chroma heartbeat: `/api/v1/heartbeat`

### 8.2 Common Upload Failures

- Unsupported file extension
- File too large
- Duplicate content hash
- Missing or invalid token

### 8.3 Common Chat Issues

- No documents uploaded yet
- Chunks not processed yet
- Context retrieval returns low relevance
- Token expired

## 9. Security Notes

- Never use weak JWT secrets in production.
- Rotate API keys regularly.
- Avoid storing sensitive secrets in plain text.
- Enforce least privilege for service accounts.

## 10. Monitoring and Reliability

Recommended checks:

- container health status
- API latency and error rate
- document processing success rate
- vector query latency
- database and cache resource usage

## 11. FAQ

### Q1: What is AI in simple terms?
AI is software that can perform tasks that usually require human intelligence, such as understanding language and making predictions.

### Q2: Why use RAG instead of only an LLM?
RAG improves factual grounding by retrieving relevant internal content before generating a response.

### Q3: Why does upload fail with "Document already exists"?
The system compares content hash and rejects identical documents to prevent duplicates.

### Q4: What should I do if chat returns no useful answer?
Upload clearer source documents, ensure processing is complete, and ask specific questions.

## 12. Test Questions You Can Ask After Upload

- "What is the difference between AI, ML, and deep learning?"
- "Explain the document processing flow in this system."
- "What is retrieval-augmented generation?"
- "Why would a duplicate document upload be rejected?"
- "Which components are responsible for authentication and vector search?"

