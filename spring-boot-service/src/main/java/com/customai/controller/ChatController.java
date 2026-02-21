package com.customai.controller;

import com.customai.dto.request.ChatRequest;
import com.customai.dto.response.ApiResponse;
import com.customai.dto.response.ChatResponse;
import com.customai.entity.ChatHistory;
import com.customai.entity.User;
import com.customai.exception.CustomException;
import com.customai.repository.UserRepository;
import com.customai.service.AIService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/chat")
@RequiredArgsConstructor
@Tag(name = "Chat", description = "Chat API endpoints")
public class ChatController {

    private final AIService aiService;
    private final UserRepository userRepository;

    @PostMapping
    @Operation(summary = "Send a chat message")
    public Mono<ApiResponse<ChatResponse>> chat(
            @Valid @RequestBody ChatRequest request,
            @AuthenticationPrincipal String username) {

        return aiService.chat(request, resolveChatUser(username).getId())
                .map(ApiResponse::success);
    }

    @PostMapping(value = "/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    @Operation(summary = "Send a chat message with streaming response")
    public Flux<String> chatStream(
            @Valid @RequestBody ChatRequest request,
            @AuthenticationPrincipal String username) {

        request.setStream(true);

        return aiService.chatStream(request, resolveChatUser(username).getId());
    }

    @GetMapping("/history/{sessionId}")
    @Operation(summary = "Get chat history for a session")
    public ApiResponse<List<ChatHistory>> getChatHistory(
            @PathVariable UUID sessionId,
            @AuthenticationPrincipal String username) {

        return ApiResponse.success(aiService.getChatHistory(resolveUserId(username), sessionId));
    }

    private UUID resolveUserId(String username) {
        return userRepository.findByUsername(username)
                .map(user -> user.getId())
                .orElseThrow(() -> new CustomException("User not found"));
    }

    private User resolveChatUser(String username) {
        User user = userRepository.findByUsername(username)
                .orElseThrow(() -> new CustomException("User not found"));

        if (!Boolean.TRUE.equals(user.getIsActive())) {
            throw new CustomException("User account is disabled");
        }

        if (Boolean.TRUE.equals(user.getChatBlocked())) {
            throw new CustomException("Chat access is blocked by admin");
        }

        return user;
    }
}

