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
public class TrainingResponse {
    private UUID id;
    private String jobType;
    private String status;
    private Integer progress;
    private Integer documentsProcessed;
    private Integer chunksCreated;
    private String errorMessage;
    private LocalDateTime createdAt;
    private LocalDateTime completedAt;
}