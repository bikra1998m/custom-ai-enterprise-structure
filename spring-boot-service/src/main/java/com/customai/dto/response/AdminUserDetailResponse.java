package com.customai.dto.response;

import com.customai.entity.Document;
import com.customai.entity.TrainingJob;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;
import java.util.List;
import java.util.UUID;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class AdminUserDetailResponse {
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
    private List<Document> recentDocuments;
    private List<TrainingJob> recentTrainingJobs;
}

