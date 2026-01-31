"""
Base agent interface and implementation with LangSmith tracing support
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
from utils.logging_config import get_logger
from utils.exceptions import AgentExecutionException
from langsmith import traceable

logger = get_logger(__name__)


class BaseAgent(ABC):
    """Base class for all agents with built-in LangSmith tracing"""
    
    def __init__(self, name: str, agent_type: str):
        self.name = name
        self.agent_type = agent_type
        self.execution_count = 0
        logger.info(f"Initialized agent: {name} ({agent_type})")
    
    async def execute(
        self,
        input_data: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute the agent with LangSmith tracing
        
        Args:
            input_data: Input data for the agent
            context: Optional execution context (includes session_id for threading)
        
        Returns:
            Agent output with metadata
        """
        context = context or {}
        session_id = context.get('session_id')
        user_id = context.get('user_id')
        
        # Prepare langsmith_extra for thread grouping (if session exists)
        if session_id:
            langsmith_extra = {
                "metadata": {
                    "session_id": session_id,  # Required for thread grouping in LangSmith UI
                    "user_id": user_id,
                    "agent_name": self.name
                }
            }
            # Call traced method with langsmith_extra
            return await self._execute_traced(
                input_data=input_data,
                context=context,
                langsmith_extra=langsmith_extra  # Special keyword argument for LangSmith
            )
        else:
            # No session - call without threading metadata
            return await self._execute_traced(
                input_data=input_data,
                context=context
            )
    
    @traceable(run_type="chain")
    async def _execute_traced(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Internal traced execution
        Note: langsmith_extra is NOT in the signature - it's handled by @traceable decorator
        """
        start_time = datetime.now()
        
        try:
            self.execution_count += 1
            
            logger.info(f"Agent {self.name} starting execution #{self.execution_count}")
            
            # Validate input
            self._validate_input(input_data)
            
            # Execute agent logic (automatically traced)
            output = await self._execute(input_data, context)
            
            # Calculate execution time
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # Add metadata
            output['_meta'] = {
                'agent_name': self.name,
                'agent_type': self.agent_type,
                'execution_time_ms': execution_time,
                'status': 'success',
                'timestamp': datetime.now().isoformat(),
                'execution_count': self.execution_count
            }
            
            logger.info(f"Agent {self.name} completed in {execution_time:.2f}ms")
            
            return output
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds() * 1000
            
            logger.error(f"Agent {self.name} failed: {str(e)}")
            
            raise AgentExecutionException(
                f"Agent execution failed: {str(e)}",
                agent_name=self.name
            )
    
    @abstractmethod
    async def _execute(
        self,
        input_data: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Agent-specific execution logic
        
        Must be implemented by subclasses
        """
        pass
    
    def _validate_input(self, input_data: Dict[str, Any]) -> None:
        """
        Validate input data
        
        Can be overridden by subclasses
        """
        if not isinstance(input_data, dict):
            raise AgentExecutionException(
                "Input data must be a dictionary",
                agent_name=self.name
            )
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent statistics"""
        return {
            'name': self.name,
            'type': self.agent_type,
            'execution_count': self.execution_count
        }
