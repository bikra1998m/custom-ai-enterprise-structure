"""
Vector store service using ChromaDB
"""
import logging
from typing import List, Dict, Any, Optional
from uuid import uuid4

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings
from app.core.constants import DOCUMENTS_COLLECTION, WEB_CONTENT_COLLECTION

logger = logging.getLogger(__name__)


class VectorStoreService:
    """Service for vector storage and retrieval using ChromaDB"""

    _client = None
    _collections = {}

    @classmethod
    def _get_client(cls) -> chromadb.HttpClient:
        """Get ChromaDB client (singleton)"""
        if cls._client is None:
            try:
                cls._client = chromadb.HttpClient(
                    host=settings.chroma_host,
                    port=settings.chroma_port,
                    settings=ChromaSettings(
                        anonymized_telemetry=False
                    )
                )
                # Test connection
                cls._client.heartbeat()
                logger.info(f"Connected to ChromaDB at {settings.chroma_host}:{settings.chroma_port}")
            except Exception as e:
                logger.error(f"Failed to connect to ChromaDB: {e}")
                cls._client = None
                raise
        return cls._client

    @classmethod
    def _get_collection(cls, name: str = DOCUMENTS_COLLECTION):
        """Get or create a collection"""
        if name not in cls._collections:
            client = cls._get_client()
            cls._collections[name] = client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"}
            )
        return cls._collections[name]

    async def health_check(self) -> bool:
        """Check if vector store is accessible"""
        try:
            client = self._get_client()
            client.heartbeat()
            return True
        except Exception as e:
            logger.error(f"Vector store health check failed: {e}")
            return False

    async def add_documents(
            self,
            document_id: str,
            chunks: List[Dict[str, Any]],
            embeddings: List[List[float]],
            metadata: Dict[str, Any],
            collection_name: str = DOCUMENTS_COLLECTION
    ):
        """Add document chunks to vector store"""
        try:
            collection = self._get_collection(collection_name)

            ids = []
            documents = []
            metadatas = []

            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_id = f"{document_id}_{idx}"
                ids.append(chunk_id)
                documents.append(chunk['text'])

                chunk_metadata = {
                    "document_id": document_id,
                    "chunk_index": idx,
                    "start_char": chunk.get('start', 0),
                    "end_char": chunk.get('end', 0),
                }
                # Add string metadata only (ChromaDB requirement)
                for key, value in metadata.items():
                    if isinstance(value, (str, int, float, bool)):
                        chunk_metadata[key] = value

                metadatas.append(chunk_metadata)

            # Add in batches to avoid memory issues
            batch_size = 100
            for i in range(0, len(ids), batch_size):
                batch_end = min(i + batch_size, len(ids))
                collection.add(
                    ids=ids[i:batch_end],
                    embeddings=embeddings[i:batch_end],
                    documents=documents[i:batch_end],
                    metadatas=metadatas[i:batch_end]
                )

            logger.info(f"Added {len(ids)} chunks to collection {collection_name}")

        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}")
            raise

    async def search(
            self,
            query_embedding: List[float],
            top_k: int = 5,
            collection_name: str = DOCUMENTS_COLLECTION,
            filter_metadata: Optional[Dict] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        try:
            collection = self._get_collection(collection_name)

            query_params = {
                "query_embeddings": [query_embedding],
                "n_results": min(top_k, collection.count()) if collection.count() > 0 else top_k,
                "include": ["documents", "metadatas", "distances"]
            }

            if filter_metadata:
                query_params["where"] = filter_metadata

            # Check if collection has documents
            if collection.count() == 0:
                logger.debug(f"Collection {collection_name} is empty")
                return []

            results = collection.query(**query_params)

            formatted_results = []
            if results and results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    formatted_results.append({
                        "content": doc,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "score": 1 - results['distances'][0][i] if results['distances'] else 0
                    })

            return formatted_results

        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []

    async def search_all_collections(
            self,
            query_embedding: List[float],
            top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search across all collections"""
        collection_results: Dict[str, List[Dict[str, Any]]] = {}

        for collection_name in [DOCUMENTS_COLLECTION, WEB_CONTENT_COLLECTION]:
            try:
                results = await self.search(
                    query_embedding=query_embedding,
                    top_k=top_k,
                    collection_name=collection_name
                )
                if results:
                    collection_results[collection_name] = results
            except Exception as e:
                logger.warning(f"Search in {collection_name} failed: {e}")

        if not collection_results:
            return []

        merged_results: List[Dict[str, Any]] = []

        # Ensure each non-empty collection contributes at least one result.
        for collection_name in [DOCUMENTS_COLLECTION, WEB_CONTENT_COLLECTION]:
            if collection_name in collection_results and collection_results[collection_name]:
                merged_results.append(collection_results[collection_name].pop(0))

        remaining_results: List[Dict[str, Any]] = []
        for results in collection_results.values():
            remaining_results.extend(results)

        remaining_results.sort(key=lambda x: x.get('score', 0), reverse=True)

        for result in remaining_results:
            if len(merged_results) >= top_k:
                break
            merged_results.append(result)

        merged_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        return merged_results[:top_k]

    async def delete_document(
            self,
            document_id: str,
            collection_name: str = DOCUMENTS_COLLECTION
    ):
        """Delete all chunks for a document"""
        try:
            collection = self._get_collection(collection_name)

            results = collection.get(
                where={"document_id": document_id},
                include=[]
            )

            if results and results['ids']:
                collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks for document {document_id}")

        except Exception as e:
            logger.error(f"Failed to delete document from vector store: {e}")

    async def delete_by_source(
            self,
            source: str,
            collection_name: str = WEB_CONTENT_COLLECTION
    ) -> int:
        """Delete chunks by source URL/path in a collection"""
        try:
            collection = self._get_collection(collection_name)

            results = collection.get(
                where={"source": source},
                include=[]
            )

            if results and results.get('ids'):
                collection.delete(ids=results['ids'])
                deleted_count = len(results['ids'])
                logger.info(
                    f"Deleted {deleted_count} chunks for source {source} in {collection_name}"
                )
                return deleted_count

        except Exception as e:
            logger.error(f"Failed to delete chunks by source {source}: {e}")

        return 0

    async def get_collection_stats(
            self,
            collection_name: str = DOCUMENTS_COLLECTION
    ) -> Dict[str, Any]:
        """Get collection statistics"""
        try:
            collection = self._get_collection(collection_name)
            return {
                "name": collection_name,
                "count": collection.count()
            }
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"name": collection_name, "count": 0, "error": str(e)}

    async def clear_collection(self, collection_name: str) -> int:
        """Delete all vectors in a specific collection"""
        try:
            collection = self._get_collection(collection_name)
            count = collection.count()
            if count <= 0:
                return 0

            all_items = collection.get(include=[])
            ids = all_items.get("ids", []) if all_items else []
            if ids:
                collection.delete(ids=ids)
            logger.info(f"Cleared {len(ids)} vectors from collection {collection_name}")
            return len(ids)
        except Exception as e:
            logger.error(f"Failed to clear collection {collection_name}: {e}")
            return 0

    async def clear_all_collections(self) -> Dict[str, int]:
        """Clear both documents and web_content collections"""
        return {
            DOCUMENTS_COLLECTION: await self.clear_collection(DOCUMENTS_COLLECTION),
            WEB_CONTENT_COLLECTION: await self.clear_collection(WEB_CONTENT_COLLECTION)
        }
