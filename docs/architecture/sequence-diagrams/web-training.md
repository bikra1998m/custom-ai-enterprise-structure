# Web Training Sequence Diagram
┌──────┐ ┌─────────────┐ ┌────────────┐ ┌─────────┐ ┌──────────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──┬───┘ └──────┬──────┘ └─────┬──────┘ └────┬────┘ └────┬─────┘
│ │ │ │ │
│ POST /training/web │ │ │ │
│ {url, depth} │ │ │ │
│────────────────────>│ │ │ │
│ │ │ │ │
│ │ Create Training Job │ │ │
│ │──────────────────────────────────────────────────────────────────>│
│ │ │ │ │
│ 202 Accepted │ │ │ │
│<────────────────────│ │ │ │
│ {job_id, status} │ │ │ │
│ │ │ │ │
│ │ [ASYNC] Start Crawl │ │ │
│ │──────────────────────>│ │ │
│ │ │ │ │
│ │ │ ┌─────────────────┐ │ │
│ │ │ │ For each page: │ │ │
│ │ │ │ │ │ │
│ │ │ │ 1. Fetch URL │ │ │
│ │ │ │ 2. Parse HTML │ │ │
│ │ │ │ 3. Extract text │ │ │
│ │ │ │ 4. Find links │ │ │
│ │ │ │ 5. Chunk text │ │ │
│ │ │ │ 6. Embed chunks │ │ │
│ │ │ │ 7. Store vectors│──────────────────────>│
│ │ │ │ 8. Update prog │──────────────────────────>│
│ │ │ └─────────────────┘ │ │
│ │ │ │ │
│ GET /training/{id} │ │ │ │
│────────────────────>│ │ │ │
│ │ │ │ │
│ │ Get Job Status │ │ │
│ │──────────────────────────────────────────────────────────────────>│
│ │ │ │ │
│ {progress, status} │ │ │ │
│<────────────────────│ │ │ │
│ │ │ │ │
┌──┴───┐ ┌──────┴──────┐ ┌─────┴──────┐ ┌────┴────┐ ┌────┴─────┐
│Client│ │ Spring Boot │ │ Python AI │ │ChromaDB │ │PostgreSQL│
└──────┘ └─────────────┘ └────────────┘ └─────────┘ └──────────┘


## Crawling Rules

1. **Same-domain only**: Only follow links within the same domain
2. **Depth limit**: Maximum crawl depth (default: 2)
3. **Page limit**: Maximum pages per crawl (default: 20)
4. **Rate limiting**: 1 second delay between requests
5. **Robots.txt**: Respect robots.txt (TODO)
6. **Content filtering**: Skip non-HTML resources

