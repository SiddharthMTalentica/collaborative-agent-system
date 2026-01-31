"""
Configuration management using Pydantic Settings
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = Field(default="collaborative-agent-system")
    environment: str = Field(default="development")
    debug: bool = Field(default=True)
    log_level: str = Field(default="INFO")
    
    # API
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_workers: int = Field(default=4)
    api_reload: bool = Field(default=True)
    
    # Database
    database_host: str = Field(default="localhost")
    database_port: int = Field(default=5432)
    database_name: str = Field(default="agentdb")
    database_user: str = Field(default="user")
    database_password: str = Field(default="password")
    database_pool_size: int = Field(default=10)
    database_max_overflow: int = Field(default=20)
    
    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )
    
    @property
    def sync_database_url(self) -> str:
        return (
            f"postgresql://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}"
        )
    
    # Redis
    redis_host: str = Field(default="localhost")
    redis_port: int = Field(default=6379)
    redis_db: int = Field(default=0)
    redis_password: str = Field(default="")
    redis_max_connections: int = Field(default=50)
    
    @property
    def redis_url(self) -> str:
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"
    
    # ChromaDB
    chroma_host: str = Field(default="localhost")
    chroma_port: int = Field(default=8001)
    chroma_collection: str = Field(default="document_chunks")
    
    # Elasticsearch
    elasticsearch_host: str = Field(default="localhost")
    elasticsearch_port: int = Field(default=9200)
    elasticsearch_index: str = Field(default="trace_logs")
    
    @property
    def elasticsearch_url(self) -> str:
        return f"http://{self.elasticsearch_host}:{self.elasticsearch_port}"
    
    # OpenAI
    openai_api_key: str = Field(default="")
    openai_model: str = Field(default="gpt-4")
    openai_embedding_model: str = Field(default="text-embedding-3-small")
    openai_temperature: float = Field(default=0.7)
    openai_max_tokens: int = Field(default=2000)
    
    # Gemini (Google AI)
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-pro")
    gemini_temperature: float = Field(default=0.7)
    gemini_max_tokens: int = Field(default=2000)
    
    # LLM Provider Selection
    llm_provider: str = Field(default="openai")  # Options: "openai", "gemini"
    
    # LangSmith (Optional - for tracing and monitoring)
    enable_langsmith: bool = Field(default=False)
    langsmith_api_key: str = Field(default="")
    langsmith_project: str = Field(default="collaborative-agent-system")
    langsmith_endpoint: str = Field(default="https://api.smith.langchain.com")
    langsmith_workspace_id: str = Field(default="")  # For org-scoped API keys
    langsmith_org_id: str = Field(default="")  # Organization ID for LangSmith
    
    # Ragie (Optional - alternative RAG backend)
    enable_ragie: bool = Field(default=False)
    ragie_api_key: str = Field(default="")
    ragie_base_url: str = Field(default="https://api.ragie.ai")
    
    # Mem0 (Optional - alternative memory backend)
    enable_mem0: bool = Field(default=False)
    mem0_api_key: str = Field(default="")
    mem0_config: dict = Field(default={
        "version": "v1.1",
        "vector_store": {
            "provider": "qdrant",
            "config": {
                "collection_name": "mem0_memories",
                "embedding_model_dims": 1536
            }
        }
    })
    
    # Security
    secret_key: str = Field(default="change-this-secret-key-in-production")
    jwt_algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=60)
    
    # Agent Settings
    max_agent_retries: int = Field(default=3)
    agent_timeout_seconds: int = Field(default=30)
    enable_guardrails: bool = Field(default=True)
    
    # RAG Settings
    chunk_size: int = Field(default=512)
    chunk_overlap: int = Field(default=50)
    top_k_retrieval: int = Field(default=5)
    similarity_threshold: float = Field(default=0.7)
    
    # Memory Settings
    working_memory_ttl: int = Field(default=3600)
    episodic_memory_limit: int = Field(default=100)
    semantic_memory_limit: int = Field(default=1000)
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=100)
    rate_limit_period: int = Field(default=60)
    
    # Monitoring
    enable_prometheus: bool = Field(default=True)
    prometheus_port: int = Field(default=9090)
    
    # File Upload
    max_upload_size_mb: int = Field(default=50)
    allowed_extensions: List[str] = Field(default=["pdf", "docx", "txt", "pptx", "png", "jpg", "jpeg"])
    
    # Test Data
    test_data_dir: str = Field(default="test_data")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
