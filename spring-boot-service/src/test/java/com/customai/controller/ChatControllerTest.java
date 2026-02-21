package com.customai.controller;

import com.customai.dto.request.ChatRequest;
import com.customai.dto.response.ChatResponse;
import com.customai.service.AIService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;
import reactor.core.publisher.Mono;

import java.util.Collections;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(ChatController.class)
class ChatControllerTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockBean
    private AIService aiService;

    @Test
    @WithMockUser
    void chat_ValidRequest_ReturnsResponse() throws Exception {
        ChatRequest request = ChatRequest.builder()
                .message("What is AI?")
                .build();

        ChatResponse response = ChatResponse.builder()
                .response("AI is artificial intelligence...")
                .sources(Collections.emptyList())
                .sessionId(UUID.randomUUID())
                .tokensUsed(50)
                .responseTimeMs(100L)
                .build();

        when(aiService.chat(any(), any())).thenReturn(Mono.just(response));

        mockMvc.perform(post("/api/v1/chat")
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.success").value(true))
                .andExpect(jsonPath("$.data.response").exists());
    }

    @Test
    @WithMockUser
    void chat_EmptyMessage_ReturnsBadRequest() throws Exception {
        ChatRequest request = ChatRequest.builder()
                .message("")
                .build();

        mockMvc.perform(post("/api/v1/chat")
                        .with(csrf())
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isBadRequest());
    }

    @Test
    void chat_Unauthorized_Returns401() throws Exception {
        ChatRequest request = ChatRequest.builder()
                .message("Test message")
                .build();

        mockMvc.perform(post("/api/v1/chat")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(request)))
                .andExpect(status().isUnauthorized());
    }
}