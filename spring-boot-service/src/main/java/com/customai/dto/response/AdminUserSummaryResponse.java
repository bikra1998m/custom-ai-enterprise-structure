package com.customai.dto.response;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.UUID;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AdminUserSummaryResponse {
    private UUID id;
    private String username;
    private String email;
    private String role;
    private Boolean active;
    private Boolean chatBlocked;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
    private Long documentCount;
    private Long trainingJobCount;
    private Long chatHistoryCount;
}

