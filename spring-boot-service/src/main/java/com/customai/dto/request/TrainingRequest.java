package com.customai.dto.request;

import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;
import org.hibernate.validator.constraints.URL;

import java.util.List;

@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class TrainingRequest {

    @NotBlank(message = "URL is required")
    @URL(message = "Invalid URL format")
    private String url;

    @Min(value = 1, message = "Depth must be at least 1")
    @Max(value = 5, message = "Depth cannot exceed 5")
    @Builder.Default
    private Integer depth = 2;

    @Min(value = 1, message = "Max pages must be at least 1")
    @Max(value = 100, message = "Max pages cannot exceed 100")
    @Builder.Default
    private Integer maxPages = 20;

    private List<String> includePaths;
    private List<String> excludePaths;
}