package com.customai.controller;

import com.customai.client.PythonAiClient;
import com.customai.dto.request.AdminUserModerationRequest;
import com.customai.dto.response.AdminUserDetailResponse;
import com.customai.dto.response.AdminUserSummaryResponse;
import com.customai.dto.response.ApiResponse;
import com.customai.entity.Document;
import com.customai.entity.TrainingJob;
import com.customai.entity.User;
import com.customai.exception.CustomException;
import com.customai.repository.ChatHistoryRepository;
import com.customai.repository.DocumentRepository;
import com.customai.repository.TrainingRepository;
import com.customai.repository.UserRepository;
import com.customai.service.DocumentService;
import com.customai.service.TrainingService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.Duration;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/admin")
@RequiredArgsConstructor
@PreAuthorize("hasRole('ADMIN')")
@Tag(name = "Admin", description = "Admin API endpoints")
public class AdminController {

    private final UserRepository userRepository;
    private final DocumentRepository documentRepository;
    private final TrainingRepository trainingRepository;
    private final ChatHistoryRepository chatHistoryRepository;
    private final DocumentService documentService;
    private final TrainingService trainingService;
    private final PythonAiClient pythonAiClient;

    @GetMapping("/stats")
    @Operation(summary = "Get system statistics")
    public ApiResponse<Map<String, Object>> getStats() {
        Map<String, Object> stats = new HashMap<>();
        stats.put("totalUsers", userRepository.count());
        stats.put("blockedUsers", userRepository.findAll().stream()
                .filter(user -> Boolean.TRUE.equals(user.getChatBlocked()))
                .count());
        stats.put("totalDocuments", documentRepository.count());
        stats.put("pendingDocuments", documentRepository.findByStatus("PENDING").size());
        stats.put("processingDocuments", documentRepository.findByStatus("PROCESSING").size());
        stats.put("totalTrainingJobs", trainingRepository.count());
        stats.put("runningJobs", trainingRepository.findByStatus("PROCESSING").size());
        stats.put("totalChatMessages", chatHistoryRepository.count());
        return ApiResponse.success(stats);
    }

    @GetMapping("/users")
    @Operation(summary = "List users with admin details")
    public ApiResponse<Page<AdminUserSummaryResponse>> listUsers(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String search
    ) {
        Pageable pageable = PageRequest.of(page, size, Sort.by("createdAt").descending());
        Page<User> users;
        if (search != null && !search.isBlank()) {
            users = userRepository.findByUsernameContainingIgnoreCaseOrEmailContainingIgnoreCase(
                    search.trim(),
                    search.trim(),
                    pageable
            );
        } else {
            users = userRepository.findAll(pageable);
        }

        Page<AdminUserSummaryResponse> response = users.map(this::toUserSummary);
        return ApiResponse.success(response);
    }

    @GetMapping("/users/{id}")
    @Operation(summary = "Get full details of a specific user")
    public ApiResponse<AdminUserDetailResponse> getUserDetails(@PathVariable UUID id) {
        User user = userRepository.findById(id)
                .orElseThrow(() -> new CustomException("User not found"));

        AdminUserDetailResponse detail = AdminUserDetailResponse.builder()
                .id(user.getId())
                .username(user.getUsername())
                .email(user.getEmail())
                .role(user.getRole())
                .active(user.getIsActive())
                .chatBlocked(user.getChatBlocked())
                .createdAt(user.getCreatedAt())
                .updatedAt(user.getUpdatedAt())
                .documentCount(documentRepository.countByUserId(user.getId()))
                .trainingJobCount(trainingRepository.countByUserId(user.getId()))
                .chatHistoryCount(chatHistoryRepository.countByUserId(user.getId()))
                .recentDocuments(documentRepository.findTop10ByUserIdOrderByCreatedAtDesc(user.getId()))
                .recentTrainingJobs(trainingRepository.findTop10ByUserIdOrderByCreatedAtDesc(user.getId()))
                .build();

        return ApiResponse.success(detail);
    }

    @PatchMapping("/users/{id}/moderation")
    @Operation(summary = "Block/unblock user chat and activate/deactivate account")
    public ApiResponse<AdminUserSummaryResponse> moderateUser(
            @PathVariable UUID id,
            @RequestBody AdminUserModerationRequest request,
            @AuthenticationPrincipal String adminUsername
    ) {
        User admin = userRepository.findByUsername(adminUsername)
                .orElseThrow(() -> new CustomException("Admin user not found"));
        User target = userRepository.findById(id)
                .orElseThrow(() -> new CustomException("User not found"));

        if (admin.getId().equals(target.getId()) && Boolean.FALSE.equals(request.getActive())) {
            throw new CustomException("Admin cannot deactivate own account");
        }

        if (request.getChatBlocked() != null) {
            target.setChatBlocked(request.getChatBlocked());
        }
        if (request.getActive() != null) {
            target.setIsActive(request.getActive());
        }

        userRepository.save(target);
        return ApiResponse.success("User moderation updated", toUserSummary(target));
    }

    @DeleteMapping("/users/{id}")
    @Operation(summary = "Delete a user and all associated data")
    @Transactional
    public ApiResponse<Map<String, Object>> deleteUser(
            @PathVariable UUID id,
            @AuthenticationPrincipal String adminUsername
    ) {
        User admin = userRepository.findByUsername(adminUsername)
                .orElseThrow(() -> new CustomException("Admin user not found"));
        User target = userRepository.findById(id)
                .orElseThrow(() -> new CustomException("User not found"));

        if (admin.getId().equals(target.getId())) {
            throw new CustomException("Admin cannot delete own account");
        }

        documentService.deleteAllDocumentsByUser(target.getId());
        trainingService.deleteAllJobsByUser(target.getId(), true);
        chatHistoryRepository.deleteByUserId(target.getId());
        userRepository.delete(target);

        Map<String, Object> result = Map.of(
                "deletedUserId", id,
                "username", target.getUsername()
        );
        return ApiResponse.success("User deleted", result);
    }

    @GetMapping("/documents")
    @Operation(summary = "List all uploaded documents")
    public ApiResponse<Page<Document>> getAllDocuments(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String status
    ) {
        Pageable pageable = PageRequest.of(page, size, Sort.by("createdAt").descending());
        return ApiResponse.success(documentService.getAllDocuments(status, pageable));
    }

    @DeleteMapping("/documents/{id}")
    @Operation(summary = "Delete any document as admin")
    public ApiResponse<Map<String, Object>> deleteDocument(@PathVariable UUID id) {
        documentService.deleteDocumentAsAdmin(id);
        return ApiResponse.success(Map.of("deletedDocumentId", id));
    }

    @GetMapping("/training/jobs")
    @Operation(summary = "List all training jobs")
    public ApiResponse<Page<TrainingJob>> getAllTrainingJobs(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        Pageable pageable = PageRequest.of(page, size, Sort.by("createdAt").descending());
        return ApiResponse.success(trainingService.getAllJobs(pageable));
    }

    @DeleteMapping("/training/jobs/{id}")
    @Operation(summary = "Delete a training job and optionally its source vectors")
    public ApiResponse<Map<String, Object>> deleteTrainingJob(
            @PathVariable UUID id,
            @RequestParam(defaultValue = "false") boolean removeSourceData
    ) {
        trainingService.deleteTrainingJobAsAdmin(id, removeSourceData);
        return ApiResponse.success(Map.of(
                "deletedTrainingJobId", id,
                "removedSourceData", removeSourceData
        ));
    }

    @DeleteMapping("/training/source")
    @Operation(summary = "Delete vectors for a specific trained URL")
    public ApiResponse<Map<String, Object>> deleteTrainingSource(@RequestParam String url) {
        Map<String, Object> result = pythonAiClient.deleteWebSource(url)
                .block(Duration.ofSeconds(30));
        return ApiResponse.success(result != null ? result : Map.of("status", "unknown"));
    }

    @PostMapping("/memory/clear")
    @Operation(summary = "Clear AI memory (vectors, documents, training jobs, chat history)")
    public ApiResponse<Map<String, Object>> clearMemory(
            @RequestParam(defaultValue = "true") boolean clearDocuments,
            @RequestParam(defaultValue = "true") boolean clearWebContent,
            @RequestParam(defaultValue = "true") boolean clearTrainingJobs,
            @RequestParam(defaultValue = "true") boolean clearChatHistory
    ) {
        Map<String, Object> pythonResult = pythonAiClient.clearMemory(
                clearDocuments,
                clearWebContent,
                clearTrainingJobs
        ).block(Duration.ofSeconds(60));

        if (clearDocuments) {
            documentService.deleteAllDocuments();
        }
        if (clearTrainingJobs) {
            trainingRepository.deleteAllInBatch();
        }
        if (clearChatHistory) {
            chatHistoryRepository.deleteAllInBatch();
        }

        Map<String, Object> result = new HashMap<>();
        result.put("python", pythonResult);
        result.put("documentsCleared", clearDocuments);
        result.put("trainingJobsCleared", clearTrainingJobs);
        result.put("chatHistoryCleared", clearChatHistory);
        return ApiResponse.success("AI memory cleared", result);
    }

    private AdminUserSummaryResponse toUserSummary(User user) {
        return AdminUserSummaryResponse.builder()
                .id(user.getId())
                .username(user.getUsername())
                .email(user.getEmail())
                .role(user.getRole())
                .active(user.getIsActive())
                .chatBlocked(user.getChatBlocked())
                .createdAt(user.getCreatedAt())
                .updatedAt(user.getUpdatedAt())
                .documentCount(documentRepository.countByUserId(user.getId()))
                .trainingJobCount(trainingRepository.countByUserId(user.getId()))
                .chatHistoryCount(chatHistoryRepository.countByUserId(user.getId()))
                .build();
    }
}

