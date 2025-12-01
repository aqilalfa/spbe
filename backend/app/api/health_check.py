"""
Health check endpoint dengan OpenAI status check
"""

from fastapi import APIRouter, Depends
from typing import Dict, Any
from app.services.llm_service import llm_service
from app.config import settings
import os

router = APIRouter()


@router.get("/llm-providers")
async def check_llm_providers():
    """
    Check status semua LLM providers
    
    Returns:
        Dict dengan status setiap provider
    """
    groq_available = llm_service.is_available("groq")
    openai_available = llm_service.is_available("openai")
    
    active_provider = llm_service.get_active_provider()
    
    # Get API key status (masked)
    def mask_key(key):
        if not key or len(key) < 10:
            return "NOT SET"
        return f"{key[:8]}...{key[-4:]}"
    
    groq_key = settings.GROQ_API_KEY or os.getenv("GROQ_API_KEY", "")
    openai_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY", "")
    
    result = {
        "active_provider": active_provider,
        "providers": {
            "groq": {
                "available": groq_available,
                "api_key_configured": bool(groq_key and groq_key != "your-groq-api-key-here"),
                "api_key_masked": mask_key(groq_key),
                "client_initialized": llm_service.groq_client is not None
            },
            "openai": {
                "available": openai_available,
                "api_key_configured": bool(openai_key and openai_key != "" and openai_key != "sk-your-openai-api-key-here"),
                "api_key_masked": mask_key(openai_key),
                "client_initialized": llm_service.openai_client is not None
            }
        }
    }
    
    return result


@router.get("/openai/test")
async def test_openai_connection():
    """
    Test koneksi ke OpenAI API dan list available models
    
    Returns:
        Dict dengan test results dan list models
    """
    if not llm_service.openai_client:
        return {
            "success": False,
            "error": "OpenAI client not initialized",
            "message": "OpenAI API key tidak dikonfigurasi atau tidak valid",
            "suggestion": "Tambahkan OPENAI_API_KEY=sk-proj-your-key-here di file .env"
        }
    
    try:
        # Test connection dengan list models
        client = llm_service.openai_client
        models_response = client.models.list()
        
        # Filter GPT models
        gpt_models = [
            {
                "id": model.id,
                "created": model.created,
                "owned_by": model.owned_by
            }
            for model in models_response.data 
            if model.id.startswith('gpt')
        ]
        
        # Sort by ID
        gpt_models.sort(key=lambda x: x["id"])
        
        return {
            "success": True,
            "message": "OpenAI API connection successful",
            "total_models": len(gpt_models),
            "models": gpt_models,
            "recommended_models": [
                "gpt-4o",
                "gpt-4o-mini",
                "gpt-4-turbo",
                "gpt-4",
                "gpt-3.5-turbo"
            ]
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Gagal koneksi ke OpenAI API",
            "suggestion": "Cek API key, network connection, atau credits di OpenAI account"
        }


@router.post("/openai/test-generation")
async def test_openai_generation():
    """
    Test OpenAI model generation dengan simple prompt
    
    Returns:
        Dict dengan test generation results
    """
    if not llm_service.openai_client:
        return {
            "success": False,
            "error": "OpenAI client not initialized"
        }
    
    try:
        test_messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello' in exactly one word."}
        ]
        
        response = llm_service.generate_chat_completion(
            messages=test_messages,
            model="gpt-4o-mini",  # Use cheapest model for test
            provider="openai",
            max_tokens=10
        )
        
        return {
            "success": True,
            "model": response.get("model"),
            "provider": response.get("provider"),
            "response": response.get("content"),
            "tokens": response.get("usage", {}).get("total_tokens", 0),
            "message": "OpenAI generation test successful"
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Gagal generate dengan OpenAI"
        }

