package com.customai.repository;

import com.customai.entity.ChatHistory;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.UUID;

@Repository
public interface ChatHistoryRepository extends JpaRepository<ChatHistory, UUID> {

    Page<ChatHistory> findByUserId(UUID userId, Pageable pageable);

    List<ChatHistory> findBySessionIdOrderByCreatedAtAsc(UUID sessionId);

    Page<ChatHistory> findByUserIdAndSessionId(UUID userId, UUID sessionId, Pageable pageable);

    @Transactional
    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("delete from ChatHistory ch where ch.sessionId = :sessionId")
    int deleteBySessionId(@Param("sessionId") UUID sessionId);

    long countByUserId(UUID userId);

    @Transactional
    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("delete from ChatHistory ch where ch.userId = :userId")
    int deleteByUserId(@Param("userId") UUID userId);
}

