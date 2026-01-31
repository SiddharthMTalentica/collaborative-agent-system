"""
ChromaDB vector store client
"""

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    CHROMADB_AVAILABLE = True
except Exception as e:
    CHROMADB_AVAILABLE = False
    chromadb = None
    ChromaSettings = None
    
from typing import List, Dict, Any, Optional
from config import settings
from utils.logging_config import get_logger

logger = get_logger(__name__)


class VectorStoreClient:
    """ChromaDB vector store wrapper"""
    
    def __init__(self):
        self.client: Optional[chromadb.HttpClient] = None
        self.collection = None
    
    def connect(self) -> None:
        """Connect to ChromaDB"""
        if not CHROMADB_AVAILABLE:
            logger.warning("ChromaDB is not available due to compatibility issues. Vector search will be disabled.")
            return
            
        try:
            self.client = chromadb.HttpClient(
                host=settings.chroma_host,
                port=settings.chroma_port,
                settings=ChromaSettings(
                    anonymized_telemetry=False
                )
            )
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=settings.chroma_collection,
                metadata={"hnsw:space": "cosine"}
            )
            
            logger.info(f"Connected to ChromaDB at {settings.chroma_host}:{settings.chroma_port}")
            logger.info(f"Collection '{settings.chroma_collection}' ready with {self.collection.count()} documents")
        except Exception as e:
            logger.error(f"Failed to connect to ChromaDB: {str(e)}")
            raise
    
    def add_documents(
        self,
        ids: List[str],
        embeddings: List[List[float]],
        documents: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """Add documents to vector store"""
        try:
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            logger.info(f"Added {len(ids)} documents to vector store")
            return True
        except Exception as e:
            logger.error(f"Error adding documents: {str(e)}")
            return False
    
    def search(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Search for similar documents"""
        try:
            results = self.collection.query(
                query_embeddings=query_embeddings,
                n_results=n_results,
                where=where
            )
            logger.info(f"Search returned {len(results['ids'][0])} results")
            return results
        except Exception as e:
            logger.error(f"Error searching documents: {str(e)}")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}
    
    def delete(self, ids: List[str]) -> bool:
        """Delete documents by IDs"""
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents from vector store")
            return True
        except Exception as e:
            logger.error(f"Error deleting documents: {str(e)}")
            return False
    
    def count(self) -> int:
        """Get document count"""
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Error getting count: {str(e)}")
            return 0
    
    def clear(self) -> bool:
        """Clear all documents from collection"""
        try:
            self.client.delete_collection(name=settings.chroma_collection)
            self.collection = self.client.create_collection(
                name=settings.chroma_collection,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("Cleared vector store collection")
            return True
        except Exception as e:
            logger.error(f"Error clearing collection: {str(e)}")
            return False


# Global vector store client instance
vector_store = VectorStoreClient()
