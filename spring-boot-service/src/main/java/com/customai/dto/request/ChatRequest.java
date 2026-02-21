package com.customai.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.UUID;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ChatRequest {

    @NotBlank(message = "Message is required")
    @Size(min = 1, max = 10000, message = "Message must be between 1 and 10000 characters")
    private String message;

    private UUID sessionId;

    @Builder.Default
    @DecimalMin(value = "0.0", message = "Temperature must be >= 0")
    @DecimalMax(value = "2.0", message = "Temperature must be <= 2")
    private Double temperature = 0.7;

    @Builder.Default
    @Min(value = 128, message = "maxTokens must be at least 128")
    @Max(value = 4096, message = "maxTokens must be <= 4096")
    private Integer maxTokens = 2800;

    @Builder.Default
    @Min(value = 1, message = "topK must be at least 1")
    @Max(value = 20, message = "topK must be <= 20")
    private Integer topK = 16;

    @Builder.Default
    private Boolean detailed = true;

    @Builder.Default
    private Boolean stream = false;
}

