"""
Ragie Integration for Alternative RAG Backend
"""

import logging
from typing import List, Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)


class RagieService:
    """Ragie RAG service integration"""
    
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.ragie.ai",
        enabled: bool = True
    ):
        self.api_key = api_key
        self.base_url = base_url
        self.enabled = enabled
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        if self.enabled and not api_key:
            logger.warning("Ragie API key not provided. Service disabled.")
            self.enabled = False
    
    async def upload_document(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Upload document to Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                with open(file_path, 'rb') as f:
                    files = {'file': f}
                    data = {'metadata': metadata or {}}
                    
                    response = await client.post(
                        f"{self.base_url}/documents",
                        headers={"Authorization": f"Bearer {self.api_key}"},
                        files=files,
                        data=data
                    )
                    
                    response.raise_for_status()
                    return response.json()
        
        except Exception as e:
            logger.error(f"Failed to upload document to Ragie: {str(e)}")
            raise
    
    async def upload_text(
        self,
        text: str,
        title: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Upload text content to Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "text": text,
                    "title": title,
                    "metadata": metadata or {}
                }
                
                response = await client.post(
                    f"{self.base_url}/documents/text",
                    headers=self.headers,
                    json=payload
                )
                
                response.raise_for_status()
                return response.json()
        
        except Exception as e:
            logger.error(f"Failed to upload text to Ragie: {str(e)}")
            raise
    
    async def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Search documents in Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "query": query,
                    "top_k": top_k,
                    "filters": filters or {}
                }
                
                response = await client.post(
                    f"{self.base_url}/search",
                    headers=self.headers,
                    json=payload
                )
                
                response.raise_for_status()
                result = response.json()
                
                # Extract results
                return result.get("results", [])
        
        except Exception as e:
            logger.error(f"Failed to search in Ragie: {str(e)}")
            raise
    
    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """Retrieve and optionally rerank results"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                payload = {
                    "query": query,
                    "top_k": top_k,
                    "rerank": rerank
                }
                
                response = await client.post(
                    f"{self.base_url}/retrieve",
                    headers=self.headers,
                    json=payload
                )
                
                response.raise_for_status()
                result = response.json()
                
                # Format results
                documents = []
                for item in result.get("chunks", []):
                    documents.append({
                        "text": item.get("text", ""),
                        "score": item.get("score", 0.0),
                        "metadata": item.get("metadata", {}),
                        "document_id": item.get("document_id", "")
                    })
                
                return documents
        
        except Exception as e:
            logger.error(f"Failed to retrieve from Ragie: {str(e)}")
            raise
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete document from Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.delete(
                    f"{self.base_url}/documents/{document_id}",
                    headers=self.headers
                )
                
                response.raise_for_status()
                return True
        
        except Exception as e:
            logger.error(f"Failed to delete document from Ragie: {str(e)}")
            return False
    
    async def list_documents(
        self,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """List documents in Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.base_url}/documents",
                    headers=self.headers,
                    params={"limit": limit, "offset": offset}
                )
                
                response.raise_for_status()
                return response.json()
        
        except Exception as e:
            logger.error(f"Failed to list documents in Ragie: {str(e)}")
            raise
    
    async def get_document(self, document_id: str) -> Dict[str, Any]:
        """Get document details from Ragie"""
        if not self.enabled:
            raise RuntimeError("Ragie service is not enabled")
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.base_url}/documents/{document_id}",
                    headers=self.headers
                )
                
                response.raise_for_status()
                return response.json()
        
        except Exception as e:
            logger.error(f"Failed to get document from Ragie: {str(e)}")
            raise
    
    async def health_check(self) -> bool:
        """Check if Ragie service is accessible"""
        if not self.enabled:
            return False
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/health",
                    headers=self.headers
                )
                
                return response.status_code == 200
        
        except Exception as e:
            logger.error(f"Ragie health check failed: {str(e)}")
            return False
