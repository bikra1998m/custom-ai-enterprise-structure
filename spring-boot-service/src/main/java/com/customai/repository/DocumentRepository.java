package com.customai.repository;

import com.customai.entity.Document;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public interface DocumentRepository extends JpaRepository<Document, UUID> {

    Page<Document> findByUserId(UUID userId, Pageable pageable);

    Page<Document> findByUserIdAndStatus(UUID userId, String status, Pageable pageable);

    Page<Document> findByStatus(String status, Pageable pageable);

    List<Document> findByStatus(String status);

    Optional<Document> findByContentHash(String contentHash);

    @Query("SELECT COUNT(d) FROM Document d WHERE d.userId = :userId")
    long countByUserId(UUID userId);

    @Query("SELECT SUM(d.fileSize) FROM Document d WHERE d.userId = :userId")
    Long getTotalFileSizeByUserId(UUID userId);

    List<Document> findByUserIdAndStatusIn(UUID userId, List<String> statuses);

    List<Document> findAllByUserId(UUID userId);

    List<Document> findTop10ByUserIdOrderByCreatedAtDesc(UUID userId);
}

