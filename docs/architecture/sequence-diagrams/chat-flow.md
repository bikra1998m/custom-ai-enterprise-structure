# Chat Flow Sequence Diagram

┌──────┐ ┌─────────────┐ ┌────────────┐ ┌─────────┐ ┌──────────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──┬───┘ └──────┬──────┘ └─────┬──────┘ └────┬────┘ └────┬─────┘
│ │ │ │ │
│ POST /api/v1/chat │ │ │ │
│ {message: "..."} │ │ │ │
│────────────────────>│ │ │ │
│ │ │ │ │
│ │ Validate JWT Token │ │ │
│ │──────────────────────>│ │ │
│ │ │ │ │
│ │ POST /api/v1/chat │ │ │
│ │ {message: "..."} │ │ │
│ │──────────────────────>│ │ │
│ │ │ │ │
│ │ │ Generate Embedding │ │
│ │ │─────────┐ │ │
│ │ │ │ │ │
│ │ │<────────┘ │ │
│ │ │ │ │
│ │ │ Search Similar Docs │ │
│ │ │─────────────────────>│ │
│ │ │ │ │
│ │ │ Top-K Results │ │
│ │ │<─────────────────────│ │
│ │ │ │ │
│ │ │ Generate Response │ │
│ │ │─────────┐ │ │
│ │ │ │ │ │
│ │ │<────────┘ │ │
│ │ │ │ │
│ │ Response + Sources │ │ │
│ │<──────────────────────│ │ │
│ │ │ │ │
│ │ │ │ Save Chat History │
│ │─────────────────────────────────────────────────────────────────>│
│ │ │ │ │
│ Chat Response │ │ │ │
│<────────────────────│ │ │ │
│ │ │ │ │
┌──┴───┐ ┌──────┴──────┐ ┌─────┴──────┐ ┌────┴────┐ ┌────┴─────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──────┘ └─────────────┘ └────────────┘ └─────────┘ └──────────┘


## Steps Description

1. **Client Request**: User sends chat message with JWT token
2. **Authentication**: Spring Boot validates JWT token
3. **Forward to AI**: Request forwarded to Python AI service
4. **Embedding Generation**: Query converted to vector embedding
5. **Vector Search**: Similar documents retrieved from ChromaDB
6. **Response Generation**: LLM generates response using context
7. **Save History**: Chat interaction saved to PostgreSQL
8. **Return Response**: Response with sources returned to client