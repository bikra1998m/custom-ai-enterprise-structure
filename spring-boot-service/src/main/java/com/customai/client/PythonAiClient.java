package com.customai.client;

import com.customai.dto.request.ChatRequest;
import com.customai.dto.request.TrainingRequest;
import com.customai.dto.response.ChatResponse;
import com.customai.dto.response.TrainingResponse;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.http.client.MultipartBodyBuilder;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.BodyInserters;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Component
@RequiredArgsConstructor
@Slf4j
public class PythonAiClient {

    private final WebClient pythonAiWebClient;

    private static final ParameterizedTypeReference<Map<String, Object>> MAP_TYPE_REF =
            new ParameterizedTypeReference<>() {
            };

    private static final ParameterizedTypeReference<List<Map<String, Object>>> LIST_MAP_TYPE_REF =
            new ParameterizedTypeReference<>() {
            };


    public Mono<ChatResponse> chat(ChatRequest request) {
        log.debug("Sending chat request to Python AI service");

        return pythonAiWebClient.post()
                .uri("/api/v1/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(buildPythonChatPayload(request))
                .retrieve()
                .bodyToMono(ChatResponse.class)
                .doOnSuccess(response -> log.debug("Received chat response"))
                .doOnError(error -> log.error("Chat request failed: {}", error.getMessage()));
    }

    public Flux<String> chatStream(ChatRequest request) {
        log.debug("Sending streaming chat request to Python AI service");

        return pythonAiWebClient.post()
                .uri("/api/v1/chat/stream")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(buildPythonChatPayload(request))
                .retrieve()
                .bodyToFlux(String.class);
    }

    private Map<String, Object> buildPythonChatPayload(ChatRequest request) {
        boolean detailed = Boolean.TRUE.equals(request.getDetailed());
        int topK = request.getTopK() != null ? request.getTopK() : (detailed ? 10 : 5);
        int maxTokens = request.getMaxTokens() != null ? request.getMaxTokens() : (detailed ? 1600 : 900);

        Map<String, Object> payload = new HashMap<>();
        payload.put("message", request.getMessage());
        payload.put("temperature", request.getTemperature() != null ? request.getTemperature() : 0.7);
        payload.put("session_id", request.getSessionId());
        payload.put("max_tokens", maxTokens);
        payload.put("top_k", topK);
        payload.put("stream", Boolean.TRUE.equals(request.getStream()));
        return payload;
    }

    public Mono<Map<String, Object>> processDocument(String documentId, byte[] content,
                                                     String filename, String contentType) {
        log.debug("Sending document to Python AI service for processing: {}", filename);

        MultipartBodyBuilder builder = new MultipartBodyBuilder();
        builder.part("file", new ByteArrayResource(content) {
            @Override
            public String getFilename() {
                return filename;
            }
        }).contentType(MediaType.parseMediaType(contentType));
        builder.part("document_id", documentId);

        return pythonAiWebClient.post()
                .uri("/api/v1/documents/process")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(BodyInserters.fromMultipartData(builder.build()))
                .retrieve()
                .bodyToMono(MAP_TYPE_REF)
                .doOnSuccess(response -> log.debug("Document processed successfully"))
                .doOnError(error -> log.error("Document processing failed: {}", error.getMessage()));
    }

    public Mono<Void> deleteDocument(String documentId) {
        log.debug("Deleting document from Python AI service: {}", documentId);

        return pythonAiWebClient.delete()
                .uri("/api/v1/documents/{documentId}", documentId)
                .retrieve()
                .bodyToMono(Void.class)
                .doOnSuccess(v -> log.debug("Document deleted successfully: {}", documentId))
                .doOnError(error -> log.error("Document deletion failed: {}", error.getMessage()));
    }

    public Mono<TrainingResponse> startWebTraining(TrainingRequest request) {
        log.debug("Starting web training for URL: {}", request.getUrl());

        return pythonAiWebClient.post()
                .uri("/api/v1/training/web")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .bodyToMono(TrainingResponse.class);
    }

    public Mono<TrainingResponse> getTrainingStatus(String jobId) {
        return pythonAiWebClient.get()
                .uri("/api/v1/training/jobs/{jobId}", jobId)
                .retrieve()
                .bodyToMono(TrainingResponse.class);
    }

    public Mono<Map<String, Object>> deleteTrainingJob(String jobId) {
        return pythonAiWebClient.delete()
                .uri("/api/v1/training/jobs/{jobId}", jobId)
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<Map<String, Object>> deleteWebSource(String sourceUrl) {
        return pythonAiWebClient.delete()
                .uri(uriBuilder -> uriBuilder
                        .path("/api/v1/training/web-source")
                        .queryParam("url", sourceUrl)
                        .build())
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<List<Map<String, Object>>> searchVectors(String query, int topK) {
        log.debug("Searching vectors: query={}, topK={}", query, topK);

        return pythonAiWebClient.post()
                .uri("/api/v1/vectors/search")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(Map.of(
                        "query", query,
                        "top_k", topK
                ))
                .retrieve()
                .bodyToMono(LIST_MAP_TYPE_REF);
    }

    public Mono<Map<String, Object>> getVectorStats() {
        log.debug("Getting vector store statistics");

        return pythonAiWebClient.get()
                .uri("/api/v1/vectors/stats")
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<Void> deleteVectorsByDocumentId(String documentId) {
        log.info("Deleting vectors for document: {}", documentId);

        return pythonAiWebClient.delete()
                .uri("/api/v1/vectors/{documentId}", documentId)
                .retrieve()
                .bodyToMono(Void.class)
                .doOnSuccess(v -> log.debug("Vectors deleted for document: {}", documentId))
                .doOnError(error -> log.error("Vector deletion failed: {}", error.getMessage()));
    }

    public Mono<Map<String, Object>> reindexVectors() {
        log.info("Starting full vector reindex");

        return pythonAiWebClient.post()
                .uri("/api/v1/vectors/reindex")
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<Map<String, Object>> getHealth() {
        return pythonAiWebClient.get()
                .uri("/health")
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<Map<String, Object>> clearMemory(boolean clearDocuments, boolean clearWebContent, boolean clearJobs) {
        return pythonAiWebClient.post()
                .uri(uriBuilder -> uriBuilder
                        .path("/api/v1/admin/memory/clear")
                        .queryParam("clear_documents", clearDocuments)
                        .queryParam("clear_web_content", clearWebContent)
                        .queryParam("clear_jobs", clearJobs)
                        .build())
                .retrieve()
                .bodyToMono(MAP_TYPE_REF);
    }

    public Mono<Boolean> isHealthy() {
        return getHealth()
                .map(health -> "healthy".equals(health.get("status")))
                .onErrorReturn(false);
    }
}

