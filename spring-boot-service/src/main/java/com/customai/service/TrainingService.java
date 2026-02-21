package com.customai.service;

import com.customai.client.PythonAiClient;
import com.customai.dto.request.TrainingRequest;
import com.customai.dto.response.TrainingResponse;
import com.customai.entity.TrainingJob;
import com.customai.exception.CustomException;
import com.customai.repository.TrainingRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.reactive.function.client.WebClientResponseException;

import java.util.ArrayList;
import java.time.Duration;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.Executor;

@Service
@RequiredArgsConstructor
@Slf4j
public class TrainingService {

    private final TrainingRepository trainingRepository;
    private final PythonAiClient pythonAiClient;
    @Qualifier("taskExecutor")
    private final Executor taskExecutor;
    private static final Duration TRAINING_STALE_TIMEOUT = Duration.ofMinutes(10);
    private static final String LEGACY_STALE_ERROR = "Marked failed: stale legacy training job";

    @Transactional
    public TrainingJob startWebTraining(TrainingRequest request, UUID userId) {
        cleanupStaleLegacyJobsForUser(userId);
        reconcileProcessingJobsForUser(userId);

        long runningJobs = trainingRepository.countActiveProcessingJobs(userId);
        if (runningJobs > 0) {
            throw new CustomException("A training job is already running");
        }

        TrainingJob job = TrainingJob.builder()
                .userId(userId)
                .jobType("WEB")
                .sourceUrl(request.getUrl())
                .status("PENDING")
                .metadata(new HashMap<>(Map.of(
                        "depth", request.getDepth(),
                        "maxPages", request.getMaxPages()
                )))
                .build();

        job = trainingRepository.save(job);
        UUID jobId = job.getId();
        TrainingRequest asyncRequest = copyTrainingRequest(request);
        taskExecutor.execute(() -> startTrainingAsync(jobId, asyncRequest));
        return job;
    }

    private TrainingRequest copyTrainingRequest(TrainingRequest request) {
        return TrainingRequest.builder()
                .url(request.getUrl())
                .depth(request.getDepth())
                .maxPages(request.getMaxPages())
                .includePaths(request.getIncludePaths() != null ? new ArrayList<>(request.getIncludePaths()) : null)
                .excludePaths(request.getExcludePaths() != null ? new ArrayList<>(request.getExcludePaths()) : null)
                .build();
    }

    public void startTrainingAsync(UUID localJobId, TrainingRequest request) {
        try {
            TrainingJob job = waitForPersistedJob(localJobId);

            job.setStatus("PROCESSING");
            job.setStartedAt(LocalDateTime.now());
            trainingRepository.save(job);

            TrainingResponse creationResponse = pythonAiClient.startWebTraining(request)
                    .block(Duration.ofSeconds(60));

            if (creationResponse == null || creationResponse.getId() == null) {
                throw new CustomException("Python training service returned empty job response");
            }

            Map<String, Object> metadata = new HashMap<>();
            if (job.getMetadata() != null) {
                metadata.putAll(job.getMetadata());
            }
            metadata.put("pythonJobId", creationResponse.getId().toString());
            job.setMetadata(metadata);
            applyTrainingResponse(job, creationResponse);
            trainingRepository.save(job);

            pollTrainingStatus(localJobId, creationResponse.getId().toString());
        } catch (Exception e) {
            failJob(localJobId, e.getMessage());
        }
    }

    private TrainingJob waitForPersistedJob(UUID localJobId) {
        final int maxAttempts = 20;
        for (int i = 0; i < maxAttempts; i++) {
            TrainingJob job = trainingRepository.findById(localJobId).orElse(null);
            if (job != null) {
                return job;
            }
            try {
                Thread.sleep(250);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new CustomException("Training initialization interrupted");
            }
        }
        throw new CustomException("Training job not found");
    }

    private void pollTrainingStatus(UUID localJobId, String pythonJobId) {
        try {
            final int maxAttempts = 1200; // ~1 hour at 3 second polling interval
            for (int attempt = 0; attempt < maxAttempts; attempt++) {
                TrainingResponse statusResponse = pythonAiClient.getTrainingStatus(pythonJobId)
                        .block(Duration.ofSeconds(30));

                if (statusResponse != null) {
                    trainingRepository.findById(localJobId).ifPresent(localJob -> {
                        applyTrainingResponse(localJob, statusResponse);
                        trainingRepository.save(localJob);
                    });

                    if (isTerminal(statusResponse.getStatus())) {
                        return;
                    }
                }

                Thread.sleep(3000);
            }

            failJob(localJobId, "Training status polling timed out");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            failJob(localJobId, "Training status polling interrupted");
        } catch (Exception e) {
            failJob(localJobId, e.getMessage());
        }
    }

    private boolean isTerminal(String status) {
        if (status == null) {
            return false;
        }
        return "COMPLETED".equalsIgnoreCase(status) || "FAILED".equalsIgnoreCase(status);
    }

    private void applyTrainingResponse(TrainingJob job, TrainingResponse response) {
        String responseStatus = response.getStatus() != null ? response.getStatus().toUpperCase() : "PROCESSING";
        if ("PENDING".equals(responseStatus)) {
            responseStatus = "PROCESSING";
        }

        job.setStatus(responseStatus);
        job.setProgress(response.getProgress() != null ? response.getProgress() : job.getProgress());
        job.setDocumentsProcessed(response.getDocumentsProcessed() != null ?
                response.getDocumentsProcessed() : job.getDocumentsProcessed());
        job.setChunksCreated(response.getChunksCreated() != null ?
                response.getChunksCreated() : job.getChunksCreated());

        if ("COMPLETED".equals(responseStatus)) {
            job.setProgress(100);
            job.setCompletedAt(LocalDateTime.now());
        } else if ("FAILED".equals(responseStatus)) {
            job.setErrorMessage(response.getErrorMessage());
            job.setCompletedAt(LocalDateTime.now());
        }
    }

    private void failJob(UUID jobId, String errorMessage) {
        trainingRepository.findById(jobId).ifPresent(job -> {
            job.setStatus("FAILED");
            job.setErrorMessage(errorMessage);
            job.setCompletedAt(LocalDateTime.now());
            trainingRepository.save(job);
        });
    }

    @Transactional
    public Page<TrainingJob> getJobs(UUID userId, Pageable pageable) {
        cleanupStaleLegacyJobsForUser(userId);
        reconcileProcessingJobsForUser(userId);
        return trainingRepository.findByUserId(userId, pageable);
    }

    @Transactional
    public Page<TrainingJob> getAllJobs(Pageable pageable) {
        cleanupStaleLegacyJobsGlobal();
        reconcileProcessingJobsGlobal();
        return trainingRepository.findAll(pageable);
    }

    public TrainingJob getJob(UUID jobId, UUID userId) {
        return trainingRepository.findById(jobId)
                .filter(job -> job.getUserId().equals(userId))
                .orElseThrow(() -> new CustomException("Training job not found"));
    }

    public TrainingJob getJobById(UUID jobId) {
        return trainingRepository.findById(jobId)
                .orElseThrow(() -> new CustomException("Training job not found"));
    }

    public TrainingResponse getJobStatus(UUID jobId, UUID userId) {
        TrainingJob job = getJob(jobId, userId);

        return TrainingResponse.builder()
                .id(job.getId())
                .jobType(job.getJobType())
                .status(job.getStatus())
                .progress(job.getProgress())
                .documentsProcessed(job.getDocumentsProcessed())
                .chunksCreated(job.getChunksCreated())
                .errorMessage(job.getErrorMessage())
                .createdAt(job.getCreatedAt())
                .completedAt(job.getCompletedAt())
                .build();
    }

    @Transactional
    public void deleteTrainingJobAsAdmin(UUID jobId, boolean removeSourceData) {
        TrainingJob job = getJobById(jobId);
        cleanupTrainingJob(job, removeSourceData);
        trainingRepository.delete(job);
    }

    @Transactional
    public void deleteAllJobsByUser(UUID userId, boolean removeSourceData) {
        for (TrainingJob job : trainingRepository.findAllByUserId(userId)) {
            cleanupTrainingJob(job, removeSourceData);
            trainingRepository.delete(job);
        }
    }

    @Transactional
    public void clearAllTrainingJobs(boolean removeSourceData) {
        Set<String> sourceUrls = new HashSet<>();
        for (TrainingJob job : trainingRepository.findAll()) {
            if (job.getSourceUrl() != null && !job.getSourceUrl().isBlank()) {
                sourceUrls.add(job.getSourceUrl());
            }
            String pythonJobId = extractPythonJobId(job);
            if (pythonJobId != null) {
                try {
                    pythonAiClient.deleteTrainingJob(pythonJobId).block(Duration.ofSeconds(20));
                } catch (Exception e) {
                    log.debug("Failed to delete python training job {}: {}", pythonJobId, e.getMessage());
                }
            }
        }

        if (removeSourceData) {
            for (String sourceUrl : sourceUrls) {
                try {
                    pythonAiClient.deleteWebSource(sourceUrl).block(Duration.ofSeconds(30));
                } catch (Exception e) {
                    log.debug("Failed to remove source vectors for {}: {}", sourceUrl, e.getMessage());
                }
            }
        }

        trainingRepository.deleteAllInBatch();
    }

    private void cleanupTrainingJob(TrainingJob job, boolean removeSourceData) {
        String pythonJobId = extractPythonJobId(job);
        if (pythonJobId != null) {
            try {
                pythonAiClient.deleteTrainingJob(pythonJobId).block(Duration.ofSeconds(20));
            } catch (Exception e) {
                log.debug("Failed to delete python training job {}: {}", pythonJobId, e.getMessage());
            }
        }

        if (removeSourceData && job.getSourceUrl() != null && !job.getSourceUrl().isBlank()) {
            try {
                pythonAiClient.deleteWebSource(job.getSourceUrl()).block(Duration.ofSeconds(30));
            } catch (Exception e) {
                log.debug("Failed to remove source vectors for {}: {}", job.getSourceUrl(), e.getMessage());
            }
        }
    }

    private String extractPythonJobId(TrainingJob job) {
        if (job.getMetadata() == null) {
            return null;
        }
        Object value = job.getMetadata().get("pythonJobId");
        return value != null ? value.toString() : null;
    }

    private void cleanupStaleLegacyJobsForUser(UUID userId) {
        int updated = trainingRepository.failStaleLegacyJobsForUser(userId, LEGACY_STALE_ERROR);
        if (updated > 0) {
            log.info("Marked {} stale legacy training jobs as FAILED for user {}", updated, userId);
        }
    }

    private void cleanupStaleLegacyJobsGlobal() {
        int updated = trainingRepository.failStaleLegacyJobsGlobal(LEGACY_STALE_ERROR);
        if (updated > 0) {
            log.info("Marked {} stale legacy training jobs as FAILED (global cleanup)", updated);
        }
    }

    private void reconcileProcessingJobsForUser(UUID userId) {
        for (TrainingJob job : trainingRepository.findByUserIdAndStatus(userId, "PROCESSING")) {
            reconcileSingleProcessingJob(job);
        }
    }

    private void reconcileProcessingJobsGlobal() {
        for (TrainingJob job : trainingRepository.findByStatus("PROCESSING")) {
            reconcileSingleProcessingJob(job);
        }
    }

    private void reconcileSingleProcessingJob(TrainingJob job) {
        String pythonJobId = extractPythonJobId(job);

        if (pythonJobId == null || pythonJobId.isBlank()) {
            if (isStale(job)) {
                markFailed(job, "Marked failed: missing pythonJobId for processing job");
            }
            return;
        }

        try {
            TrainingResponse statusResponse = pythonAiClient.getTrainingStatus(pythonJobId)
                    .block(Duration.ofSeconds(20));

            if (statusResponse != null) {
                applyTrainingResponse(job, statusResponse);
                trainingRepository.save(job);
            } else if (isStale(job)) {
                markFailed(job, "Marked failed: python trainer returned empty status");
            }
        } catch (WebClientResponseException.NotFound e) {
            markFailed(job, "Marked failed: python training job no longer exists");
        } catch (Exception e) {
            if (isStale(job)) {
                markFailed(job, "Marked failed: lost sync with python trainer");
            }
        }
    }

    private boolean isStale(TrainingJob job) {
        LocalDateTime updatedAt = job.getUpdatedAt() != null ? job.getUpdatedAt() : job.getCreatedAt();
        if (updatedAt == null) {
            return false;
        }
        return updatedAt.isBefore(LocalDateTime.now().minus(TRAINING_STALE_TIMEOUT));
    }

    private void markFailed(TrainingJob job, String errorMessage) {
        job.setStatus("FAILED");
        job.setErrorMessage(errorMessage);
        job.setCompletedAt(LocalDateTime.now());
        trainingRepository.save(job);
    }
}

