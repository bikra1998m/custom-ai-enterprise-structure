package com.customai.service;

import com.customai.client.PythonAiClient;
import com.customai.entity.Document;
import com.customai.exception.CustomException;
import com.customai.repository.DocumentRepository;
import com.customai.util.FileUtil;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.time.Duration;
import java.util.List;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Slf4j
public class DocumentService {

    private final DocumentRepository documentRepository;
    private final PythonAiClient pythonAiClient;
    private final FileUtil fileUtil;

    @Value("${app.storage.documents:/app/storage/documents}")
    private String documentsPath;

    private static final long MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

    @Transactional
    public Document uploadDocument(MultipartFile file, UUID userId) {
        validateFile(file);

        try {
            String originalFilename = file.getOriginalFilename();
            String contentHash = fileUtil.calculateHash(file.getBytes());

            documentRepository.findByContentHash(contentHash)
                    .ifPresent(existing -> {
                        throw new CustomException("Document already exists: " + existing.getFilename());
                    });

            String filename = UUID.randomUUID() + "_" + originalFilename;
            Path storagePath = Paths.get(documentsPath, filename);

            Files.createDirectories(storagePath.getParent());

            Files.write(storagePath, file.getBytes());

            Document document = Document.builder()
                    .userId(userId)
                    .filename(filename)
                    .originalFilename(originalFilename)
                    .fileType(fileUtil.getFileType(originalFilename))
                    .fileSize(file.getSize())
                    .contentHash(contentHash)
                    .storagePath(storagePath.toString())
                    .status("PENDING")
                    .build();

            document = documentRepository.save(document);

            processDocumentAsync(document, file.getBytes(), file.getContentType());

            return document;

        } catch (IOException e) {
            log.error("Failed to save document: {}", e.getMessage());
            throw new CustomException("Failed to save document");
        }
    }

    @Async("documentProcessingExecutor")
    public void processDocumentAsync(Document document, byte[] content, String contentType) {
        try {
            document.setStatus("PROCESSING");
            documentRepository.save(document);

            pythonAiClient.processDocument(
                    document.getId().toString(),
                    content,
                    document.getOriginalFilename(),
                    contentType
            ).subscribe(
                    result -> {
                        document.setStatus("COMPLETED");
                        document.setChunkCount((Integer) result.getOrDefault("chunk_count", 0));
                        document.setProcessedAt(LocalDateTime.now());
                        documentRepository.save(document);
                        log.info("Document processed successfully: {}", document.getId());
                    },
                    error -> {
                        document.setStatus("FAILED");
                        document.setErrorMessage(error.getMessage());
                        documentRepository.save(document);
                        log.error("Document processing failed: {}", error.getMessage());
                    }
            );

        } catch (Exception e) {
            document.setStatus("FAILED");
            document.setErrorMessage(e.getMessage());
            documentRepository.save(document);
            log.error("Document processing failed: {}", e.getMessage());
        }
    }

    public Page<Document> getDocuments(UUID userId, String status, Pageable pageable) {
        if (status != null && !status.isEmpty()) {
            return documentRepository.findByUserIdAndStatus(userId, status, pageable);
        }
        return documentRepository.findByUserId(userId, pageable);
    }

    public Document getDocument(UUID documentId, UUID userId) {
        return documentRepository.findById(documentId)
                .filter(doc -> doc.getUserId().equals(userId))
                .orElseThrow(() -> new CustomException("Document not found"));
    }

    public Page<Document> getAllDocuments(String status, Pageable pageable) {
        if (status != null && !status.isEmpty()) {
            return documentRepository.findByStatus(status.toUpperCase(), pageable);
        }
        return documentRepository.findAll(pageable);
    }

    public Document getDocumentById(UUID documentId) {
        return documentRepository.findById(documentId)
                .orElseThrow(() -> new CustomException("Document not found"));
    }

    @Transactional
    public void deleteDocument(UUID documentId, UUID userId) {
        Document document = getDocument(documentId, userId);
        deleteDocumentInternal(document);
    }

    @Transactional
    public void deleteDocumentAsAdmin(UUID documentId) {
        Document document = getDocumentById(documentId);
        deleteDocumentInternal(document);
    }

    @Transactional
    public void deleteAllDocumentsByUser(UUID userId) {
        List<Document> documents = documentRepository.findAllByUserId(userId);
        for (Document document : documents) {
            deleteDocumentInternal(document);
        }
    }

    @Transactional
    public void deleteAllDocuments() {
        List<Document> documents = documentRepository.findAll();
        for (Document document : documents) {
            deleteDocumentInternal(document);
        }
    }

    private void deleteDocumentInternal(Document document) {
        try {
            pythonAiClient.deleteDocument(document.getId().toString())
                    .block(Duration.ofSeconds(20));
        } catch (Exception e) {
            log.warn("Failed to delete vectors for document {}: {}", document.getId(), e.getMessage());
        }

        try {
            Path path = Paths.get(document.getStoragePath());
            Files.deleteIfExists(path);
            documentRepository.delete(document);
        } catch (IOException e) {
            log.error("Failed to delete document file: {}", e.getMessage());
            throw new CustomException("Failed to delete document");
        }
    }

    private void validateFile(MultipartFile file) {
        if (file.isEmpty()) {
            throw new CustomException("File is empty");
        }

        if (file.getSize() > MAX_FILE_SIZE) {
            throw new CustomException("File size exceeds maximum limit of 50MB");
        }

        String filename = file.getOriginalFilename();
        if (!fileUtil.isAllowedFileType(filename)) {
            throw new CustomException("File type not supported");
        }
    }
}

