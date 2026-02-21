package com.customai.service;

import com.customai.client.PythonAiClient;
import com.customai.dto.request.ChatRequest;
import com.customai.dto.response.ChatResponse;
import com.customai.entity.ChatHistory;
import com.customai.repository.ChatHistoryRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Slf4j
public class AIService {

    private final PythonAiClient pythonAiClient;
    private final ChatHistoryRepository chatHistoryRepository;

    public Mono<ChatResponse> chat(ChatRequest request, UUID userId) {
        UUID sessionId = request.getSessionId() != null ?
                request.getSessionId() : UUID.randomUUID();

        long startTime = System.currentTimeMillis();

        return pythonAiClient.chat(request)
                .map(response -> {
                    response.setSessionId(sessionId);
                    response.setResponseTimeMs(System.currentTimeMillis() - startTime);

                    // Save to history asynchronously
                    saveChatHistory(userId, sessionId, request.getMessage(), response);

                    return response;
                });
    }

    public Flux<String> chatStream(ChatRequest request, UUID userId) {
        return pythonAiClient.chatStream(request);
    }

    public List<ChatHistory> getChatHistory(UUID userId, UUID sessionId) {
        return chatHistoryRepository.findBySessionIdOrderByCreatedAtAsc(sessionId);
    }

    private void saveChatHistory(UUID userId, UUID sessionId, String message,
                                 ChatResponse response) {
        try {
            List<Map<String, Object>> sources = response.getSources() != null ?
                    response.getSources().stream()
                            .map(s -> {
                                Map<String, Object> source = new HashMap<>();
                                source.put("documentId",
                                        s.getDocumentId() != null ? s.getDocumentId().toString() : null);
                                source.put("documentName", s.getDocumentName());
                                source.put("relevanceScore", s.getRelevanceScore());
                                return source;
                            })
                            .collect(Collectors.toList()) : null;

            ChatHistory history = ChatHistory.builder()
                    .userId(userId)
                    .sessionId(sessionId)
                    .message(message)
                    .response(response.getResponse())
                    .sources(sources)
                    .tokensUsed(response.getTokensUsed())
                    .responseTimeMs(response.getResponseTimeMs() != null ?
                            response.getResponseTimeMs().intValue() : null)
                    .build();

            chatHistoryRepository.save(history);
        } catch (Exception e) {
            log.error("Failed to save chat history: {}", e.getMessage());
        }
    }
}
