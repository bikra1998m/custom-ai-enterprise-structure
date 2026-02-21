package com.customai.repository;

import com.customai.entity.TrainingJob;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository
public interface TrainingRepository extends JpaRepository<TrainingJob, UUID> {

    Page<TrainingJob> findByUserId(UUID userId, Pageable pageable);

    List<TrainingJob> findByStatus(String status);

    List<TrainingJob> findByUserIdAndStatus(UUID userId, String status);

    long countByUserIdAndStatus(UUID userId, String status);

    long countByUserId(UUID userId);

    List<TrainingJob> findAllByUserId(UUID userId);

    List<TrainingJob> findTop10ByUserIdOrderByCreatedAtDesc(UUID userId);

    @Query(
            value = """
                    SELECT COUNT(*) FROM training_jobs t
                    WHERE t.user_id = :userId
                      AND t.status = 'PROCESSING'
                      AND (t.metadata->>'pythonJobId') IS NOT NULL
                      AND t.updated_at >= (CURRENT_TIMESTAMP - INTERVAL '15 minutes')
                    """,
            nativeQuery = true
    )
    long countActiveProcessingJobs(@Param("userId") UUID userId);

    @Modifying
    @Query(
            value = """
                    UPDATE training_jobs
                    SET status = 'FAILED',
                        error_message = :errorMessage,
                        completed_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE user_id = :userId
                      AND status IN ('PENDING', 'PROCESSING')
                      AND (metadata->>'pythonJobId') IS NULL
                      AND updated_at < (CURRENT_TIMESTAMP - INTERVAL '5 minutes')
                    """,
            nativeQuery = true
    )
    int failStaleLegacyJobsForUser(@Param("userId") UUID userId, @Param("errorMessage") String errorMessage);

    @Modifying
    @Query(
            value = """
                    UPDATE training_jobs
                    SET status = 'FAILED',
                        error_message = :errorMessage,
                        completed_at = CURRENT_TIMESTAMP,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE status IN ('PENDING', 'PROCESSING')
                      AND (metadata->>'pythonJobId') IS NULL
                      AND updated_at < (CURRENT_TIMESTAMP - INTERVAL '5 minutes')
                    """,
            nativeQuery = true
    )
    int failStaleLegacyJobsGlobal(@Param("errorMessage") String errorMessage);
}

