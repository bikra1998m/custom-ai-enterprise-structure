package com.customai.controller;

import com.customai.dto.request.TrainingRequest;
import com.customai.dto.response.ApiResponse;
import com.customai.dto.response.TrainingResponse;
import com.customai.entity.TrainingJob;
import com.customai.exception.CustomException;
import com.customai.repository.UserRepository;
import com.customai.service.TrainingService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/v1/training")
@RequiredArgsConstructor
@PreAuthorize("hasRole('ADMIN')")
@Tag(name = "Training", description = "Training API endpoints")
public class TrainingController {

    private final TrainingService trainingService;
    private final UserRepository userRepository;

    @PostMapping("/web")
    @ResponseStatus(HttpStatus.ACCEPTED)
    @Operation(summary = "Start training from web URL")
    public ApiResponse<TrainingJob> startWebTraining(
            @Valid @RequestBody TrainingRequest request,
            @AuthenticationPrincipal String username) {

        TrainingJob job = trainingService.startWebTraining(request, resolveUserId(username));
        return ApiResponse.success("Training job started", job);
    }

    @GetMapping("/jobs")
    @Operation(summary = "List training jobs")
    public ApiResponse<Page<TrainingJob>> getJobs(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @AuthenticationPrincipal String username) {

        PageRequest pageRequest = PageRequest.of(page, size, Sort.by("createdAt").descending());
        return ApiResponse.success(trainingService.getJobs(resolveUserId(username), pageRequest));
    }

    @GetMapping("/jobs/{id}")
    @Operation(summary = "Get training job status")
    public ApiResponse<TrainingResponse> getJobStatus(
            @PathVariable UUID id,
            @AuthenticationPrincipal String username) {

        return ApiResponse.success(trainingService.getJobStatus(id, resolveUserId(username)));
    }

    private UUID resolveUserId(String username) {
        return userRepository.findByUsername(username)
                .map(user -> user.getId())
                .orElseThrow(() -> new CustomException("User not found"));
    }
}

