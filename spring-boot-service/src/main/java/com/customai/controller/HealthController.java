package com.customai.controller;

import com.customai.client.PythonAiClient;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;

import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/health")
@RequiredArgsConstructor
@Tag(name = "Health", description = "Health check endpoints")
public class HealthController {

    private final PythonAiClient pythonAiClient;

    @GetMapping
    @Operation(summary = "Basic health check")
    public ResponseEntity<Map<String, Object>> health() {
        Map<String, Object> response = new HashMap<>();
        response.put("status", "UP");
        response.put("timestamp", LocalDateTime.now());
        response.put("service", "spring-boot-service");
        return ResponseEntity.ok(response);
    }

    @GetMapping("/full")
    @Operation(summary = "Full system health check")
    public Mono<ResponseEntity<Map<String, Object>>> fullHealth() {
        return pythonAiClient.getHealth()
                .map(pythonHealth -> {
                    Map<String, Object> response = new HashMap<>();
                    response.put("status", "UP");
                    response.put("timestamp", LocalDateTime.now());
                    response.put("services", Map.of(
                            "spring-boot", "UP",
                            "python-ai", pythonHealth.getOrDefault("status", "UNKNOWN")
                    ));
                    return ResponseEntity.ok(response);
                })
                .onErrorReturn(ResponseEntity.ok(Map.of(
                        "status", "DEGRADED",
                        "timestamp", LocalDateTime.now(),
                        "services", Map.of(
                                "spring-boot", "UP",
                                "python-ai", "DOWN"
                        )
                )));
    }
}