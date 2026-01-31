"""
LangSmith Integration for Tracing and Monitoring
"""

import logging
from typing import Optional, Dict, Any, Callable
import functools
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)


class LangSmithTracer:
    """LangSmith tracing integration"""
    
    def __init__(
        self,
        api_key: str,
        project: str,
        endpoint: str = "https://api.smith.langchain.com",
        enabled: bool = True
    ):
        self.api_key = api_key
        self.project = project
        self.endpoint = endpoint
        self.enabled = enabled
        self.client = None
        
        if self.enabled:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize LangSmith client"""
        try:
            from langsmith import Client
            
            self.client = Client(
                api_url=self.endpoint,
                api_key=self.api_key
            )
            
            # Set environment variables for LangChain integration
            import os
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_API_KEY"] = self.api_key
            os.environ["LANGCHAIN_PROJECT"] = self.project
            os.environ["LANGCHAIN_ENDPOINT"] = self.endpoint
            
            logger.info(f"LangSmith tracing enabled for project: {self.project}")
        
        except ImportError:
            logger.warning("LangSmith package not installed. Tracing disabled. Run: pip install langsmith")
            self.enabled = False
        except Exception as e:
            logger.error(f"Failed to initialize LangSmith client: {str(e)}")
            self.enabled = False
    
    def trace_agent(self, agent_name: str):
        """Decorator to trace agent execution"""
        def decorator(func: Callable):
            @functools.wraps(func)
            async def async_wrapper(*args, **kwargs):
                if not self.enabled or not self.client:
                    return await func(*args, **kwargs)
                
                # Create trace
                run_id = None
                start_time = datetime.utcnow()
                
                try:
                    # Extract query from kwargs or args
                    query = kwargs.get("query") or (args[0] if args else None)
                    
                    # Create run
                    run = self.client.create_run(
                        name=agent_name,
                        run_type="chain",
                        inputs={"query": str(query)},
                        project_name=self.project,
                        start_time=start_time
                    )
                    run_id = run.id
                    
                    # Execute function
                    result = await func(*args, **kwargs)
                    
                    # Update run with success
                    self.client.update_run(
                        run_id=run_id,
                        outputs={"result": result},
                        end_time=datetime.utcnow()
                    )
                    
                    return result
                
                except Exception as e:
                    # Update run with error
                    if run_id:
                        self.client.update_run(
                            run_id=run_id,
                            error=str(e),
                            end_time=datetime.utcnow()
                        )
                    raise
            
            @functools.wraps(func)
            def sync_wrapper(*args, **kwargs):
                if not self.enabled or not self.client:
                    return func(*args, **kwargs)
                
                # Create trace
                run_id = None
                start_time = datetime.utcnow()
                
                try:
                    # Extract query from kwargs or args
                    query = kwargs.get("query") or (args[0] if args else None)
                    
                    # Create run
                    run = self.client.create_run(
                        name=agent_name,
                        run_type="chain",
                        inputs={"query": str(query)},
                        project_name=self.project,
                        start_time=start_time
                    )
                    run_id = run.id
                    
                    # Execute function
                    result = func(*args, **kwargs)
                    
                    # Update run with success
                    self.client.update_run(
                        run_id=run_id,
                        outputs={"result": result},
                        end_time=datetime.utcnow()
                    )
                    
                    return result
                
                except Exception as e:
                    # Update run with error
                    if run_id:
                        self.client.update_run(
                            run_id=run_id,
                            error=str(e),
                            end_time=datetime.utcnow()
                        )
                    raise
            
            # Return appropriate wrapper based on function type
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        
        return decorator
    
    def trace_llm_call(
        self,
        prompt: str,
        response: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Trace LLM call"""
        if not self.enabled or not self.client:
            return
        
        try:
            self.client.create_run(
                name=f"llm_call_{model}",
                run_type="llm",
                inputs={"prompt": prompt},
                outputs={"response": response},
                extra=metadata or {},
                project_name=self.project
            )
        except Exception as e:
            logger.error(f"Failed to trace LLM call: {str(e)}")
    
    def trace_retrieval(
        self,
        query: str,
        documents: list,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Trace retrieval operation"""
        if not self.enabled or not self.client:
            return
        
        try:
            self.client.create_run(
                name="retrieval",
                run_type="retriever",
                inputs={"query": query},
                outputs={"documents": documents},
                extra=metadata or {},
                project_name=self.project
            )
        except Exception as e:
            logger.error(f"Failed to trace retrieval: {str(e)}")
    
    def log_feedback(
        self,
        run_id: str,
        score: float,
        feedback_text: Optional[str] = None
    ):
        """Log feedback for a run"""
        if not self.enabled or not self.client:
            return
        
        try:
            self.client.create_feedback(
                run_id=run_id,
                key="user_score",
                score=score,
                comment=feedback_text
            )
        except Exception as e:
            logger.error(f"Failed to log feedback: {str(e)}")


# Global tracer instance
_tracer: Optional[LangSmithTracer] = None


def initialize_langsmith(
    api_key: str,
    project: str,
    endpoint: str = "https://api.smith.langchain.com",
    enabled: bool = True
) -> LangSmithTracer:
    """Initialize global LangSmith tracer"""
    global _tracer
    _tracer = LangSmithTracer(
        api_key=api_key,
        project=project,
        endpoint=endpoint,
        enabled=enabled
    )
    return _tracer


def get_tracer() -> Optional[LangSmithTracer]:
    """Get global tracer instance"""
    return _tracer


def trace_agent(agent_name: str):
    """Convenience decorator for agent tracing"""
    def decorator(func):
        if _tracer and _tracer.enabled:
            return _tracer.trace_agent(agent_name)(func)
        return func
    return decorator
