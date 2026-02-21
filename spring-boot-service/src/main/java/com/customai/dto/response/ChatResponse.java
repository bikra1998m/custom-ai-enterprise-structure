package com.customai.dto.response;

import com.fasterxml.jackson.annotation.JsonAlias;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;
import java.util.UUID;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatResponse {
    private String response;
    private List<Source> sources;

    @JsonAlias("session_id")
    private UUID sessionId;

    @JsonAlias("tokens_used")
    private Integer tokensUsed;

    @JsonAlias("response_time_ms")
    private Long responseTimeMs;

    @Data
    @NoArgsConstructor
    @AllArgsConstructor
    @Builder
    public static class Source {

        @JsonAlias("document_id")
        private UUID documentId;

        @JsonAlias("document_name")
        private String documentName;

        @JsonAlias("chunk_index")
        private Integer chunkIndex;

        @JsonAlias("relevance_score")
        private Double relevanceScore;
        private String content;
    }
}

