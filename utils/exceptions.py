"""
Custom exceptions for the agent system
"""


class AgentSystemException(Exception):
    """Base exception for all agent system errors"""
    
    def __init__(self, message: str, error_code: str = "AGENT_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class DatabaseException(AgentSystemException):
    """Database-related errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "DB_ERROR")


class DocumentProcessingException(AgentSystemException):
    """Document processing errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "DOC_PROC_ERROR")


class EmbeddingException(AgentSystemException):
    """Embedding generation errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "EMBEDDING_ERROR")


class VectorStoreException(AgentSystemException):
    """Vector store operation errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "VECTOR_STORE_ERROR")


class AgentExecutionException(AgentSystemException):
    """Agent execution errors"""
    
    def __init__(self, message: str, agent_name: str = "Unknown"):
        self.agent_name = agent_name
        super().__init__(f"{agent_name}: {message}", "AGENT_EXEC_ERROR")


class MemoryException(AgentSystemException):
    """Memory operation errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "MEMORY_ERROR")


class GuardrailViolationException(AgentSystemException):
    """Guardrail violation errors"""
    
    def __init__(self, message: str, violation_type: str = "UNKNOWN"):
        self.violation_type = violation_type
        super().__init__(f"Guardrail violation ({violation_type}): {message}", "GUARDRAIL_VIOLATION")


class LLMException(AgentSystemException):
    """LLM API errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "LLM_ERROR")


class ConfigurationException(AgentSystemException):
    """Configuration errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "CONFIG_ERROR")


class AuthenticationException(AgentSystemException):
    """Authentication errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "AUTH_ERROR")


class RateLimitException(AgentSystemException):
    """Rate limiting errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "RATE_LIMIT_ERROR")


class ValidationException(AgentSystemException):
    """Input validation errors"""
    
    def __init__(self, message: str):
        super().__init__(message, "VALIDATION_ERROR")
