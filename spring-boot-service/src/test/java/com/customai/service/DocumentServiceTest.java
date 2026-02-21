package com.customai.service;

import com.customai.client.PythonAiClient;
import com.customai.entity.Document;
import com.customai.exception.CustomException;
import com.customai.repository.DocumentRepository;
import com.customai.util.FileUtil;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.util.ReflectionTestUtils;

import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class DocumentServiceTest {

    @Mock
    private DocumentRepository documentRepository;

    @Mock
    private PythonAiClient pythonAiClient;

    @Mock
    private FileUtil fileUtil;

    @InjectMocks
    private DocumentService documentService;

    @BeforeEach
    void setUp() {
        ReflectionTestUtils.setField(documentService, "documentsPath", "/tmp/test-docs");
    }

    @Test
    void uploadDocument_ValidFile_ReturnsDocument() {
        MockMultipartFile file = new MockMultipartFile(
                "file",
                "test.pdf",
                "application/pdf",
                "test content".getBytes()
        );

        UUID userId = UUID.randomUUID();

        when(fileUtil.isAllowedFileType("test.pdf")).thenReturn(true);
        when(fileUtil.getFileType("test.pdf")).thenReturn("pdf");
        when(fileUtil.calculateHash(any())).thenReturn("abc123");
        when(documentRepository.findByContentHash("abc123")).thenReturn(Optional.empty());
        when(documentRepository.save(any())).thenAnswer(inv -> {
            Document doc = inv.getArgument(0);
            doc.setId(UUID.randomUUID());
            return doc;
        });

        Document result = documentService.uploadDocument(file, userId);

        assertNotNull(result);
        assertNotNull(result.getId());
        assertEquals("PENDING", result.getStatus());
        verify(documentRepository).save(any());
    }

    @Test
    void uploadDocument_EmptyFile_ThrowsException() {
        MockMultipartFile file = new MockMultipartFile(
                "file",
                "test.pdf",
                "application/pdf",
                new byte[0]
        );

        UUID userId = UUID.randomUUID();

        assertThrows(CustomException.class, () ->
                documentService.uploadDocument(file, userId));
    }

    @Test
    void uploadDocument_UnsupportedType_ThrowsException() {
        MockMultipartFile file = new MockMultipartFile(
                "file",
                "test.exe",
                "application/octet-stream",
                "test content".getBytes()
        );

        UUID userId = UUID.randomUUID();

        when(fileUtil.isAllowedFileType("test.exe")).thenReturn(false);

        assertThrows(CustomException.class, () ->
                documentService.uploadDocument(file, userId));
    }

    @Test
    void uploadDocument_DuplicateFile_ThrowsException() {
        MockMultipartFile file = new MockMultipartFile(
                "file",
                "test.pdf",
                "application/pdf",
                "test content".getBytes()
        );

        UUID userId = UUID.randomUUID();
        Document existingDoc = Document.builder()
                .id(UUID.randomUUID())
                .filename("existing.pdf")
                .build();

        when(fileUtil.isAllowedFileType("test.pdf")).thenReturn(true);
        when(fileUtil.calculateHash(any())).thenReturn("abc123");
        when(documentRepository.findByContentHash("abc123")).thenReturn(Optional.of(existingDoc));

        assertThrows(CustomException.class, () ->
                documentService.uploadDocument(file, userId));
    }
}