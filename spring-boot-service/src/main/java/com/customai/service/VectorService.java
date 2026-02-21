package com.customai.service;

import com.customai.client.PythonAiClient;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.Map;

@Service
@RequiredArgsConstructor
@Slf4j
public class VectorService {

    private final PythonAiClient pythonAiClient;

    /**
     * Search for similar documents based on query
     */
    public Mono<List<Map<String, Object>>> searchSimilar(String query, int topK) {
        log.debug("Searching for similar documents: query={}, topK={}", query, topK);
        return pythonAiClient.searchVectors(query, topK);
    }

    /**
     * Get vector store statistics
     */
    public Mono<Map<String, Object>> getStats() {
        log.debug("Getting vector store stats");
        return pythonAiClient.getVectorStats();
    }

    /**
     * Delete vectors by document ID
     */
    public Mono<Void> deleteByDocumentId(String documentId) {
        log.info("Deleting vectors for document: {}", documentId);
        return pythonAiClient.deleteVectorsByDocumentId(documentId);
    }

    /**
     * Reindex all documents
     */
    public Mono<Map<String, Object>> reindexAll() {
        log.info("Starting full reindex");
        return pythonAiClient.reindexVectors();
    }

    /**
     * Check if vector store is healthy
     */
    public Mono<Boolean> isVectorStoreHealthy() {
        return pythonAiClient.isHealthy();
    }
}