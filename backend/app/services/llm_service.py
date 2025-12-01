"""
LLM Service with Multi-Provider Support (Groq & OpenAI)
Provides text generation capabilities for RAG chat system
"""

import os
from typing import List, Dict, Any, Optional, Iterator
import logging

from app.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for LLM text generation with multi-provider support
    
    Features:
    - Chat completion with Groq or OpenAI models
    - Streaming response support
    - Token counting and management
    - Error handling and retries
    - Provider switching at runtime
    """
    
    def __init__(self):
        """Initialize LLM clients (Groq and OpenAI)"""
        # Groq client
        self.groq_api_key = settings.GROQ_API_KEY
        self.groq_client = None
        
        if not self.groq_api_key or self.groq_api_key == "your-groq-api-key-here":
            logger.warning("Groq API key not configured.")
        else:
            try:
                from groq import Groq as GroqClient
                self.groq_client = GroqClient(api_key=self.groq_api_key)
                logger.info("Groq client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize Groq client: {e}")
                self.groq_client = None
        
        # OpenAI client
        self.openai_api_key = settings.OPENAI_API_KEY
        self.openai_client = None
        
        if not self.openai_api_key or self.openai_api_key == "" or self.openai_api_key == "sk-your-openai-api-key-here":
            logger.warning("OpenAI API key not configured. OpenAI models will not be available.")
        else:
            try:
                from openai import OpenAI as OpenAIClient
                self.openai_client = OpenAIClient(api_key=self.openai_api_key)
                logger.info("OpenAI client initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
                self.openai_client = None
        
        # Log available providers
        available_providers = []
        if self.groq_client:
            available_providers.append("Groq")
        if self.openai_client:
            available_providers.append("OpenAI")
        
        if available_providers:
            logger.info(f"Available LLM providers: {', '.join(available_providers)}")
        else:
            logger.error("WARNING: No LLM providers available! Please configure at least one API key (GROQ_API_KEY or OPENAI_API_KEY)")
        
        # Default provider (can be changed via environment variable)
        self.default_provider = os.getenv("LLM_PROVIDER", settings.LLM_PROVIDER).lower()
        
        # Default settings (will be overridden based on provider)
        self.max_tokens = settings.GROQ_MAX_TOKENS
        self.temperature = settings.GROQ_TEMPERATURE
        self.top_p = settings.GROQ_TOP_P
    
    def is_available(self, provider: Optional[str] = None) -> bool:
        """Check if LLM service is available for provider"""
        provider = provider or self.default_provider
        
        if provider == "openai":
            return self.openai_client is not None
        else:  # default to groq
            return self.groq_client is not None
    
    def get_active_provider(self) -> str:
        """Get currently active provider"""
        return os.getenv("LLM_PROVIDER", self.default_provider).lower()
    
    def _get_client(self, provider: Optional[str] = None):
        """
        Get client for specified provider.
        Raises detailed error if provider is not available (NO FALLBACK).
        """
        provider = provider or self.get_active_provider()
        provider = provider.lower()
        
        # Check OpenAI provider
        if provider == "openai":
            if self.openai_client:
                return self.openai_client, "openai"
            
            # Build detailed error message for OpenAI
            error_details = []
            error_details.append(f"⚠️  OpenAI provider tidak dapat digunakan.")
            error_details.append("")
            error_details.append("🔍 PENYEBAB:")
            
            # Check API key
            api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")
            if not api_key or api_key == "" or api_key == "sk-your-openai-api-key-here":
                error_details.append("   1. ❌ OPENAI_API_KEY tidak dikonfigurasi atau kosong")
                error_details.append("      → Cek file .env di folder backend/")
                error_details.append("      → Pastikan ada baris: OPENAI_API_KEY=sk-proj-your-key-here")
            else:
                error_details.append("   1. ✅ OPENAI_API_KEY sudah dikonfigurasi")
                
                # Check if library is installed
                try:
                    import openai
                    error_details.append("   2. ✅ Library 'openai' sudah terinstall")
                except ImportError:
                    error_details.append("   2. ❌ Library 'openai' belum terinstall")
                    error_details.append("      → Install dengan: pip install openai==1.12.0")
                    error_details.append("      → Atau: pip install -r requirements.txt")
            
            # Check client initialization error
            if not self.openai_client:
                error_details.append("   3. ❌ OpenAI client gagal diinisialisasi saat startup")
                error_details.append("      → Kemungkinan API key tidak valid atau expired")
                error_details.append("      → Cek log backend saat startup untuk detail error")
            
            error_details.append("")
            error_details.append("💡 SOLUSI:")
            error_details.append("   1. Pastikan OPENAI_API_KEY valid di file .env")
            error_details.append("   2. Pastikan library 'openai' terinstall: pip install openai==1.12.0")
            error_details.append("   3. Restart backend server setelah mengubah .env")
            error_details.append("   4. Jika masih error, cek API key di platform OpenAI: https://platform.openai.com/api-keys")
            
            error_msg = "\n".join(error_details)
            logger.error(f"OpenAI provider requested but not available:\n{error_msg}")
            raise RuntimeError(error_msg)
        
        # Check Groq provider
        elif provider == "groq":
            if self.groq_client:
                return self.groq_client, "groq"
            
            # Build detailed error message for Groq
            error_details = []
            error_details.append(f"⚠️  Groq provider tidak dapat digunakan.")
            error_details.append("")
            error_details.append("🔍 PENYEBAB:")
            
            # Check API key
            api_key = settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
            if not api_key or api_key == "your-groq-api-key-here":
                error_details.append("   1. ❌ GROQ_API_KEY tidak dikonfigurasi atau kosong")
                error_details.append("      → Cek file .env di folder backend/")
                error_details.append("      → Pastikan ada baris: GROQ_API_KEY=your-groq-api-key-here")
            else:
                error_details.append("   1. ✅ GROQ_API_KEY sudah dikonfigurasi")
                
                # Check if library is installed
                try:
                    import groq
                    error_details.append("   2. ✅ Library 'groq' sudah terinstall")
                except ImportError:
                    error_details.append("   2. ❌ Library 'groq' belum terinstall")
                    error_details.append("      → Install dengan: pip install groq==0.4.2")
                    error_details.append("      → Atau: pip install -r requirements.txt")
            
            # Check client initialization error
            if not self.groq_client:
                error_details.append("   3. ❌ Groq client gagal diinisialisasi saat startup")
                error_details.append("      → Kemungkinan API key tidak valid atau expired")
                error_details.append("      → Cek log backend saat startup untuk detail error")
            
            error_details.append("")
            error_details.append("💡 SOLUSI:")
            error_details.append("   1. Pastikan GROQ_API_KEY valid di file .env")
            error_details.append("   2. Pastikan library 'groq' terinstall: pip install groq==0.4.2")
            error_details.append("   3. Restart backend server setelah mengubah .env")
            error_details.append("   4. Jika masih error, cek API key di platform Groq: https://console.groq.com/keys")
            
            error_msg = "\n".join(error_details)
            logger.error(f"Groq provider requested but not available:\n{error_msg}")
            raise RuntimeError(error_msg)
        
        else:
            raise ValueError(f"Unknown provider: {provider}. Supported providers: 'groq', 'openai'")
    
    def generate_chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate chat completion (non-streaming)
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens to generate
            top_p: Nucleus sampling parameter
            model: Model to use (override default)
            provider: Provider to use ('groq' or 'openai'), defaults to LLM_PROVIDER
            
        Returns:
            Dict with response and metadata
        """
        client, active_provider = self._get_client(provider)
        
        # Get default model based on provider
        if model:
            active_model = model
        elif active_provider == "openai":
            active_model = os.getenv("OPENAI_MODEL") or settings.OPENAI_MODEL
        else:
            active_model = os.getenv("GROQ_MODEL") or settings.GROQ_MODEL
        
        # Get default settings based on provider
        if active_provider == "openai":
            default_max_tokens = settings.OPENAI_MAX_TOKENS
            default_temperature = settings.OPENAI_TEMPERATURE
            default_top_p = settings.OPENAI_TOP_P
        else:
            default_max_tokens = settings.GROQ_MAX_TOKENS
            default_temperature = settings.GROQ_TEMPERATURE
            default_top_p = settings.GROQ_TOP_P
        
        logger.info(f"Using {active_provider.upper()} model: {active_model} (provider: {active_provider})")
        
        try:
            response = client.chat.completions.create(
                model=active_model,
                messages=messages,
                temperature=temperature or default_temperature,
                max_tokens=max_tokens or default_max_tokens,
                top_p=top_p or default_top_p,
                stream=False
            )
            
            # Extract response data (both Groq and OpenAI have same structure)
            choice = response.choices[0]
            usage = response.usage
            
            result = {
                "content": choice.message.content,
                "role": choice.message.role,
                "finish_reason": choice.finish_reason,
                "model": response.model,
                "provider": active_provider,
                "usage": {
                    "prompt_tokens": usage.prompt_tokens if usage else 0,
                    "completion_tokens": usage.completion_tokens if usage else 0,
                    "total_tokens": usage.total_tokens if usage else 0
                },
                "response_id": response.id
            }
            
            logger.info(f"Generated completion: {usage.total_tokens if usage else 0} tokens")
            return result
            
        except Exception as e:
            logger.error(f"Error generating completion with {active_provider}: {e}")
            raise RuntimeError(f"LLM generation failed: {str(e)}")
    
    def generate_chat_completion_stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        top_p: Optional[float] = None,
        model: Optional[str] = None,
        provider: Optional[str] = None
    ) -> Iterator[str]:
        """
        Generate chat completion with streaming
        
        Args:
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Maximum tokens
            top_p: Nucleus sampling
            model: Model to use
            provider: Provider to use ('groq' or 'openai'), defaults to LLM_PROVIDER
            
        Yields:
            Text chunks as they arrive
        """
        client, active_provider = self._get_client(provider)
        
        # Get default model based on provider
        if model:
            active_model = model
        elif active_provider == "openai":
            active_model = os.getenv("OPENAI_MODEL") or settings.OPENAI_MODEL
        else:
            active_model = os.getenv("GROQ_MODEL") or settings.GROQ_MODEL
        
        # Get default settings based on provider
        if active_provider == "openai":
            default_max_tokens = settings.OPENAI_MAX_TOKENS
            default_temperature = settings.OPENAI_TEMPERATURE
            default_top_p = settings.OPENAI_TOP_P
        else:
            default_max_tokens = settings.GROQ_MAX_TOKENS
            default_temperature = settings.GROQ_TEMPERATURE
            default_top_p = settings.GROQ_TOP_P
        
        logger.info(f"Using {active_provider.upper()} model for streaming: {active_model}")
        
        try:
            stream = client.chat.completions.create(
                model=active_model,
                messages=messages,
                temperature=temperature or default_temperature,
                max_tokens=max_tokens or default_max_tokens,
                top_p=top_p or default_top_p,
                stream=True
            )
            
            total_content = ""
            
            for chunk in stream:
                if chunk.choices:
                    delta = chunk.choices[0].delta
                    if delta.content:
                        content = delta.content
                        total_content += content
                        yield content
            
            logger.info(f"Streamed completion: ~{len(total_content)} characters")
            
        except Exception as e:
            logger.error(f"Error in streaming completion with {active_provider}: {e}")
            raise RuntimeError(f"LLM streaming failed: {str(e)}")
    
    def count_tokens_estimate(self, text: str) -> int:
        """
        Estimate token count (rough approximation)
        
        Args:
            text: Text to count tokens for
            
        Returns:
            Estimated token count
        """
        # Rough estimate: ~4 characters per token for English
        # More accurate would use tiktoken library
        return len(text) // 4
    
    def build_chat_messages(
        self,
        system_prompt: str,
        user_query: str,
        context: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None
    ) -> List[Dict[str, str]]:
        """
        Build messages list for chat completion
        
        Args:
            system_prompt: System instruction
            user_query: User's question
            context: Retrieved context (for RAG)
            history: Previous conversation history
            
        Returns:
            List of message dicts
        """
        messages = []
        
        # Add system prompt
        if context:
            system_with_context = f"{system_prompt}\n\n**Context:**\n{context}"
            messages.append({"role": "system", "content": system_with_context})
        else:
            messages.append({"role": "system", "content": system_prompt})
        
        # Add conversation history
        if history:
            messages.extend(history)
        
        # Add current user query
        messages.append({"role": "user", "content": user_query})
        
        return messages
    
    def get_available_models(self, provider: Optional[str] = None) -> List[str]:
        """
        Get list of available models for provider
        
        Args:
            provider: Provider name ('groq' or 'openai'), None for all
            
        Returns:
            List of model names
        """
        provider = provider or self.get_active_provider()
        
        if provider == "openai":
            return [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-4",
                "gpt-3.5-turbo"
            ]
        else:  # groq
            return [
                "llama-3.3-70b-versatile",
                "llama-3.1-8b-instant",
                "llama-3.2-90b-vision-preview",
                "mixtral-8x7b-32768",
                "gemma2-9b-it"
            ]


# Global instance
llm_service = LLMService()
