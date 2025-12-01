"""Legacy base class for pre-agentic agents.

Prefer using `app.agentic.base.BaseAgent` for new development. This module will
be removed after the migration is complete.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Abstract base class for all agents
    
    All agents must implement:
    - analyze(): Main analysis method
    - can_handle(): Check if agent can handle the query
    """
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.execution_count = 0
        self.total_execution_time = 0.0
        self.success_count = 0
        self.failure_count = 0
        
        logger.info(f"Initialized agent: {self.name}")
    
    @abstractmethod
    async def analyze(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        context: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Main analysis method - must be implemented by subclasses
        
        Args:
            query: User query
            documents: Retrieved documents/chunks
            context: Formatted context string
            **kwargs: Additional parameters
            
        Returns:
            Analysis result dictionary
        """
        pass
    
    @abstractmethod
    def can_handle(self, query: str, **kwargs) -> bool:
        """
        Check if this agent can handle the query
        
        Args:
            query: User query
            **kwargs: Additional parameters
            
        Returns:
            True if agent can handle, False otherwise
        """
        pass
    
    async def execute(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        context: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Execute agent with logging and error handling
        
        Args:
            query: User query
            documents: Retrieved documents
            context: Formatted context
            **kwargs: Additional parameters
            
        Returns:
            Execution result with metadata
        """
        start_time = datetime.now()
        self.execution_count += 1
        
        try:
            logger.info(f"[{self.name}] Executing analysis...")
            
            # Run analysis
            result = await self.analyze(
                query=query,
                documents=documents,
                context=context,
                **kwargs
            )
            
            # Track success
            self.success_count += 1
            execution_time = (datetime.now() - start_time).total_seconds()
            self.total_execution_time += execution_time
            
            logger.info(f"[{self.name}] Analysis complete in {execution_time:.2f}s")
            
            # Add metadata
            result['agent_metadata'] = {
                'agent_name': self.name,
                'execution_time': execution_time,
                'success': True,
                'timestamp': datetime.now().isoformat()
            }
            
            return result
            
        except Exception as e:
            self.failure_count += 1
            execution_time = (datetime.now() - start_time).total_seconds()
            self.total_execution_time += execution_time
            
            logger.error(f"[{self.name}] Analysis failed: {e}")
            
            return {
                'success': False,
                'error': str(e),
                'agent_metadata': {
                    'agent_name': self.name,
                    'execution_time': execution_time,
                    'success': False,
                    'timestamp': datetime.now().isoformat()
                }
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get agent performance statistics"""
        avg_time = (
            self.total_execution_time / self.execution_count 
            if self.execution_count > 0 
            else 0.0
        )
        
        success_rate = (
            self.success_count / self.execution_count 
            if self.execution_count > 0 
            else 0.0
        )
        
        return {
            'name': self.name,
            'description': self.description,
            'total_executions': self.execution_count,
            'successful_executions': self.success_count,
            'failed_executions': self.failure_count,
            'success_rate': success_rate,
            'total_time': self.total_execution_time,
            'average_time': avg_time
        }
    
    def reset_stats(self):
        """Reset performance statistics"""
        self.execution_count = 0
        self.total_execution_time = 0.0
        self.success_count = 0
        self.failure_count = 0
        logger.info(f"[{self.name}] Statistics reset")





