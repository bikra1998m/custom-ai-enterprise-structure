package com.customai.service;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;

import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class AuditService {

    private final JdbcTemplate jdbcTemplate;

    /**
     * Log an audit event asynchronously
     */
    @Async
    public void logEvent(UUID userId, String action, String entityType,
                         UUID entityId, Map<String, Object> details) {
        try {
            String sql = """
                INSERT INTO audit_logs (user_id, action, entity_type, entity_id, new_value)
                VALUES (?, ?, ?, ?, ?::jsonb)
            """;

            String detailsJson = details != null ?
                    convertToJson(details) : null;

            jdbcTemplate.update(sql,
                    userId,
                    action,
                    entityType,
                    entityId,
                    detailsJson
            );

            log.debug("Audit logged: action={}, entityType={}, entityId={}",
                    action, entityType, entityId);

        } catch (Exception e) {
            log.error("Failed to log audit event: {}", e.getMessage());
        }
    }

    /**
     * Log document upload event
     */
    public void logDocumentUpload(UUID userId, UUID documentId, String filename) {
        logEvent(userId, "DOCUMENT_UPLOAD", "DOCUMENT", documentId,
                Map.of("filename", filename));
    }

    /**
     * Log document deletion event
     */
    public void logDocumentDelete(UUID userId, UUID documentId) {
        logEvent(userId, "DOCUMENT_DELETE", "DOCUMENT", documentId, null);
    }

    /**
     * Log training job start
     */
    public void logTrainingStart(UUID userId, UUID jobId, String jobType, String source) {
        logEvent(userId, "TRAINING_START", "TRAINING_JOB", jobId,
                Map.of("jobType", jobType, "source", source));
    }

    /**
     * Log chat interaction
     */
    public void logChatInteraction(UUID userId, UUID sessionId, int tokensUsed) {
        logEvent(userId, "CHAT", "CHAT_SESSION", sessionId,
                Map.of("tokensUsed", tokensUsed));
    }

    /**
     * Log login event
     */
    public void logLogin(UUID userId, String ipAddress) {
        logEvent(userId, "LOGIN", "USER", userId,
                Map.of("ipAddress", ipAddress != null ? ipAddress : "unknown"));
    }

    /**
     * Log failed login attempt
     */
    public void logFailedLogin(String username, String ipAddress) {
        logEvent(null, "LOGIN_FAILED", "USER", null,
                Map.of("username", username, "ipAddress", ipAddress != null ? ipAddress : "unknown"));
    }

    private String convertToJson(Map<String, Object> map) {
        try {
            StringBuilder json = new StringBuilder("{");
            boolean first = true;
            for (Map.Entry<String, Object> entry : map.entrySet()) {
                if (!first) json.append(",");
                json.append("\"").append(entry.getKey()).append("\":");
                Object value = entry.getValue();
                if (value instanceof String) {
                    json.append("\"").append(value).append("\"");
                } else {
                    json.append(value);
                }
                first = false;
            }
            json.append("}");
            return json.toString();
        } catch (Exception e) {
            return "{}";
        }
    }
}