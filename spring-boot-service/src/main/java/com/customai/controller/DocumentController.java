package com.customai.controller;

import com.customai.dto.response.ApiResponse;
import com.customai.entity.Document;
import com.customai.exception.CustomException;
import com.customai.repository.UserRepository;
import com.customai.service.DocumentService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.UUID;

@RestController
@RequestMapping("/api/v1/documents")
@RequiredArgsConstructor
@Tag(name = "Documents", description = "Document management API")
public class DocumentController {

    private final DocumentService documentService;
    private final UserRepository userRepository;

    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    @Operation(summary = "Upload a document for processing")
    public ApiResponse<Document> uploadDocument(
            @RequestParam("file") MultipartFile file,
            @AuthenticationPrincipal String username) {

        Document document = documentService.uploadDocument(file, resolveUserId(username));
        return ApiResponse.success("Document uploaded successfully", document);
    }

    @GetMapping
    @Operation(summary = "List all documents")
    public ApiResponse<Page<Document>> getDocuments(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String status,
            @AuthenticationPrincipal String username) {

        PageRequest pageRequest = PageRequest.of(page, size, Sort.by("createdAt").descending());
        return ApiResponse.success(documentService.getDocuments(resolveUserId(username), status, pageRequest));
    }

    @GetMapping("/{id}")
    @Operation(summary = "Get document details")
    public ApiResponse<Document> getDocument(
            @PathVariable UUID id,
            @AuthenticationPrincipal String username) {

        return ApiResponse.success(documentService.getDocument(id, resolveUserId(username)));
    }

    @DeleteMapping("/{id}")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @Operation(summary = "Delete a document")
    public void deleteDocument(
            @PathVariable UUID id,
            @AuthenticationPrincipal String username) {

        documentService.deleteDocument(id, resolveUserId(username));
    }

    private UUID resolveUserId(String username) {
        return userRepository.findByUsername(username)
                .map(user -> user.getId())
                .orElseThrow(() -> new CustomException("User not found"));
    }
}

