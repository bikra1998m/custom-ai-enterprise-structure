package com.customai.repository;

import com.customai.entity.Document;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.orm.jpa.DataJpaTest;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.test.context.ActiveProfiles;

import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

@DataJpaTest
@ActiveProfiles("test")
class DocumentRepositoryTest {

    @Autowired
    private DocumentRepository documentRepository;

    @Test
    void save_ValidDocument_ReturnsSavedDocument() {
        Document document = Document.builder()
                .userId(UUID.randomUUID())
                .filename("test.pdf")
                .originalFilename("test.pdf")
                .fileType("pdf")
                .fileSize(1024L)
                .status("PENDING")
                .build();

        Document saved = documentRepository.save(document);

        assertNotNull(saved.getId());
        assertEquals("test.pdf", saved.getFilename());
        assertEquals("PENDING", saved.getStatus());
    }

    @Test
    void findByUserId_ExistingUser_ReturnsDocuments() {
        UUID userId = UUID.randomUUID();

        Document doc1 = Document.builder()
                .userId(userId)
                .filename("doc1.pdf")
                .fileType("pdf")
                .status("COMPLETED")
                .build();

        Document doc2 = Document.builder()
                .userId(userId)
                .filename("doc2.pdf")
                .fileType("pdf")
                .status("PENDING")
                .build();

        documentRepository.save(doc1);
        documentRepository.save(doc2);

        Page<Document> result = documentRepository.findByUserId(userId, PageRequest.of(0, 10));

        assertEquals(2, result.getTotalElements());
    }

    @Test
    void findByContentHash_ExistingHash_ReturnsDocument() {
        String hash = "abc123hash";

        Document document = Document.builder()
                .userId(UUID.randomUUID())
                .filename("test.pdf")
                .fileType("pdf")
                .contentHash(hash)
                .status("COMPLETED")
                .build();

        documentRepository.save(document);

        Optional<Document> result = documentRepository.findByContentHash(hash);

        assertTrue(result.isPresent());
        assertEquals(hash, result.get().getContentHash());
    }

    @Test
    void findByContentHash_NonExistingHash_ReturnsEmpty() {
        Optional<Document> result = documentRepository.findByContentHash("nonexistent");

        assertFalse(result.isPresent());
    }
}