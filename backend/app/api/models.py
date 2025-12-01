"""
API routes for model management
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
import os

from ..api.dependencies import get_current_user
from ..models.user import User
from ..config import settings

router = APIRouter()


class ModelInfo(BaseModel):
    """Model information"""
    id: str
    name: str
    type: str
    provider: str
    created: str
    lastUpdated: str
    status: str
    description: Optional[str] = None


class SetActiveModelRequest(BaseModel):
    """Request to set active model"""
    model_id: str


class ModelTestRequest(BaseModel):
    """Request to test model API"""
    query: str
    model_id: Optional[str] = None


# Available models from Groq and OpenAI
AVAILABLE_MODELS = [
    # Groq Models
    {
        "id": "llama-3.3-70b-versatile",
        "name": "LLaMA 3.3 70B Versatile",
        "type": "Language Model",
        "provider": "Groq",
        "created": "2024-10-01",
        "lastUpdated": "2025-01-15",
        "status": "active",
        "description": "70B parameters. Highest quality model. Best for complex analysis and reasoning. 12K TPM, 100K TPD throughput.",
        "rpm": 30,
        "tpm": 12000,
        "tpd": 100000
    },
    {
        "id": "llama-3.1-8b-instant",
        "name": "LLaMA 3.1 8B Instant",
        "type": "Language Model",
        "provider": "Groq",
        "created": "2024-07-01",
        "lastUpdated": "2024-11-20",
        "status": "active",
        "description": "8B parameters. Fastest model with ultra-quick responses. Perfect for high-volume queries. 6K TPM, 500K TPD.",
        "rpm": 30,
        "tpm": 6000,
        "tpd": 500000
    },
    {
        "id": "meta-llama/llama-4-maverick-17b-128e-instruct",
        "name": "LLaMA 4 Maverick 17B",
        "type": "Language Model",
        "provider": "Groq",
        "created": "2024-11-01",
        "lastUpdated": "2025-01-20",
        "status": "active",
        "description": "17B parameters with 128 experts. Balanced speed and quality. Instruction-tuned. 6K TPM, 500K TPD.",
        "rpm": 30,
        "tpm": 6000,
        "tpd": 500000
    },
    {
        "id": "meta-llama/llama-guard-4-12b",
        "name": "LLaMA Guard 4 12B",
        "type": "Language Model",
        "provider": "Groq",
        "created": "2024-10-15",
        "lastUpdated": "2025-01-18",
        "status": "active",
        "description": "12B parameters. High-throughput production model. Excellent reliability. 15K TPM, 500K TPD.",
        "rpm": 30,
        "tpm": 15000,
        "tpd": 500000
    },
    {
        "id": "groq/compound",
        "name": "Groq Compound",
        "type": "Language Model",
        "provider": "Groq",
        "created": "2024-12-01",
        "lastUpdated": "2025-01-22",
        "status": "active",
        "description": "Specialized compound model. Ultra-high throughput 70K TPM. Advanced performance for specific tasks.",
        "rpm": 30,
        "tpm": 70000,
        "tpd": 70000
    },
    # OpenAI Models
    {
        "id": "gpt-4o",
        "name": "GPT-4o",
        "type": "Language Model",
        "provider": "OpenAI",
        "created": "2024-05-13",
        "lastUpdated": "2024-12-01",
        "status": "active",
        "description": "Most advanced OpenAI model. Optimized for speed and quality. Best for complex tasks requiring deep understanding.",
        "rpm": 500,
        "tpm": 10000000,
        "tpd": 0
    },
    {
        "id": "gpt-4o-mini",
        "name": "GPT-4o Mini",
        "type": "Language Model",
        "provider": "OpenAI",
        "created": "2024-07-18",
        "lastUpdated": "2024-12-01",
        "status": "active",
        "description": "Smaller, faster, and cheaper version of GPT-4o. Optimized for speed and cost efficiency while maintaining high quality.",
        "rpm": 500,
        "tpm": 10000000,
        "tpd": 0
    },
    {
        "id": "gpt-4-turbo",
        "name": "GPT-4 Turbo",
        "type": "Language Model",
        "provider": "OpenAI",
        "created": "2023-11-06",
        "lastUpdated": "2024-04-09",
        "status": "active",
        "description": "Enhanced GPT-4 with improved knowledge cutoff and higher rate limits. Best for tasks requiring extensive knowledge.",
        "rpm": 500,
        "tpm": 300000,
        "tpd": 0
    },
    {
        "id": "gpt-4",
        "name": "GPT-4",
        "type": "Language Model",
        "provider": "OpenAI",
        "created": "2023-03-14",
        "lastUpdated": "2024-01-01",
        "status": "active",
        "description": "Original GPT-4 model. High-quality outputs for complex reasoning tasks. Lower rate limits than Turbo.",
        "rpm": 500,
        "tpm": 10000,
        "tpd": 0
    },
    {
        "id": "gpt-3.5-turbo",
        "name": "GPT-3.5 Turbo",
        "type": "Language Model",
        "provider": "OpenAI",
        "created": "2023-03-01",
        "lastUpdated": "2024-06-20",
        "status": "active",
        "description": "Fast and cost-effective model. Good balance between quality and speed. Ideal for high-volume applications.",
        "rpm": 500,
        "tpm": 10000000,
        "tpd": 0
    },
    # Embedding Model
    {
        "id": "all-minilm-l6-v2",
        "name": "all-MiniLM-L6-v2",
        "type": "Embedding Model",
        "provider": "SentenceTransformers",
        "created": "2023-05-10",
        "lastUpdated": "2024-08-22",
        "status": "active",
        "description": "Compact embedding model with 384 dimensions for semantic similarity",
        "rpm": 0,
        "tpm": 0,
        "tpd": 0
    }
]


@router.get("", response_model=List[ModelInfo])
async def get_models(current_user: User = Depends(get_current_user)):
    """
    Get list of available models
    """
    return AVAILABLE_MODELS


@router.get("/active")
async def get_active_model(current_user: User = Depends(get_current_user)):
    """
    Get currently active model and provider
    """
    from ..config import settings
    
    # Get active provider
    active_provider = os.getenv("LLM_PROVIDER", settings.LLM_PROVIDER).lower()
    
    # Get active model based on provider
    if active_provider == "openai":
        active_model_id = os.getenv("OPENAI_MODEL", settings.OPENAI_MODEL)
    else:
        active_model_id = os.getenv("GROQ_MODEL", settings.GROQ_MODEL)
    
    # Find model in available models
    active_model = next(
        (m for m in AVAILABLE_MODELS if m["id"] == active_model_id),
        None
    )
    
    if not active_model:
        # Default to first model of active provider
        active_model = next(
            (m for m in AVAILABLE_MODELS if m["provider"].lower() == active_provider and m["type"] == "Language Model"),
            AVAILABLE_MODELS[0]  # Fallback to first model
        )
    
    return {
        "model_id": active_model["id"],
        "model_name": active_model["name"],
        "provider": active_model["provider"],
        "type": active_model["type"],
        "active_provider": active_provider
    }


@router.post("/set-active")
async def set_active_model(
    request: SetActiveModelRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Set active model for user
    
    Updates the model environment variable based on provider to switch the active model.
    Also updates LLM_PROVIDER environment variable.
    """
    # Validate model exists
    model = next(
        (m for m in AVAILABLE_MODELS if m["id"] == request.model_id),
        None
    )
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    # Only allow switching language models, not embedding models
    if model["type"] == "Embedding Model":
        raise HTTPException(
            status_code=400, 
            detail="Cannot switch embedding model"
        )
    
    # Determine provider and update appropriate environment variable
    provider = model["provider"].lower()
    
    if provider == "openai":
        os.environ["OPENAI_MODEL"] = request.model_id
        os.environ["LLM_PROVIDER"] = "openai"
    else:  # groq (default)
        os.environ["GROQ_MODEL"] = request.model_id
        os.environ["LLM_PROVIDER"] = "groq"
    
    return {
        "success": True,
        "message": f"Active model set to {model['name']} ({provider.upper()})",
        "model_id": request.model_id,
        "provider": provider
    }


@router.post("/test")
async def test_model(
    request: ModelTestRequest,
    current_user: User = Depends(get_current_user)
):
    """
    Test model with a query
    
    Uses the currently active model (set via /set-active endpoint).
    If model_id is provided in request, it will temporarily use that model for this test only.
    """
    from ..services.rag_service import RAGService
    
    try:
        rag_service = RAGService()
        
        # Use model_id from request if provided, otherwise use current active model
        if request.model_id:
            # Temporarily override for this test
            model_id = request.model_id
            original_model = os.getenv("GROQ_MODEL")
            os.environ["GROQ_MODEL"] = model_id
            restore_model = True
        else:
            # Use currently active model (set by /set-active)
            model_id = os.getenv("GROQ_MODEL", "mixtral-8x7b-32768")
            restore_model = False
        
        # Perform RAG query
        result = await rag_service.answer_question(
            query=request.query,
            top_k=3,
            similarity_threshold=0.3
        )
        
        # Restore original model if we temporarily changed it
        if restore_model and 'original_model' in locals():
            os.environ["GROQ_MODEL"] = original_model
        
        return {
            "success": True,
            "query": request.query,
            "model_id": model_id,
            "model_name": next((m["name"] for m in AVAILABLE_MODELS if m["id"] == model_id), model_id),
            "answer": result["answer"],
            "accuracy_percentage": result.get("accuracy_percentage", 0),
            "confidence_level": result.get("confidence_level", "unknown"),
            "sources_count": len(result.get("sources", []))
        }
        
    except Exception as e:
        # Restore original model on error
        if 'restore_model' in locals() and restore_model and 'original_model' in locals():
            os.environ["GROQ_MODEL"] = original_model
        raise HTTPException(
            status_code=500,
            detail=f"Model test failed: {str(e)}"
        )


@router.get("/api-endpoint")
async def get_api_endpoint(current_user: User = Depends(get_current_user)):
    """
    Get API endpoint information for active provider
    """
    from ..config import settings
    
    active_provider = os.getenv("LLM_PROVIDER", settings.LLM_PROVIDER).lower()
    
    if active_provider == "openai":
        current_model = os.getenv("OPENAI_MODEL", settings.OPENAI_MODEL)
        endpoint = "https://api.openai.com/v1/chat/completions"
    else:
        current_model = os.getenv("GROQ_MODEL", settings.GROQ_MODEL)
        endpoint = "https://api.groq.com/openai/v1/chat/completions"
    
    return {
        "endpoint": endpoint,
        "provider": active_provider.upper(),
        "groq_endpoint": "https://api.groq.com/openai/v1/chat/completions",
        "openai_endpoint": "https://api.openai.com/v1/chat/completions",
        "embeddings_model": "all-minilm-l6-v2",
        "embeddings_provider": "SentenceTransformers (Local)",
        "current_model": current_model
    }


@router.get("/token-info")
async def get_token_info(current_user: User = Depends(get_current_user)):
    """
    Get API token information for active provider (masked for security)
    """
    from ..config import settings
    
    active_provider = os.getenv("LLM_PROVIDER", settings.LLM_PROVIDER).lower()
    
    if active_provider == "openai":
        api_key = settings.OPENAI_API_KEY if settings.OPENAI_API_KEY else os.getenv("OPENAI_API_KEY", "")
        provider_name = "OpenAI"
    else:
        api_key = settings.GROQ_API_KEY if settings.GROQ_API_KEY else os.getenv("GROQ_API_KEY", "")
        provider_name = "Groq"
    
    # Mask the API key for security
    if len(api_key) > 10:
        masked_key = f"{api_key[:8]}{'*' * (len(api_key) - 12)}{api_key[-4:]}"
    else:
        masked_key = "*" * 20
    
    # Also return info for both providers
    groq_key = settings.GROQ_API_KEY if settings.GROQ_API_KEY else os.getenv("GROQ_API_KEY", "")
    openai_key = settings.OPENAI_API_KEY if settings.OPENAI_API_KEY else os.getenv("OPENAI_API_KEY", "")
    
    def mask_key(key):
        if len(key) > 10:
            return f"{key[:8]}{'*' * (len(key) - 12)}{key[-4:]}"
        return "*" * 20
    
    return {
        "api_key_masked": masked_key,
        "provider": provider_name,
        "status": "active" if api_key else "not_configured",
        "active_provider": active_provider,
        "providers": {
            "groq": {
                "status": "active" if groq_key else "not_configured",
                "api_key_masked": mask_key(groq_key)
            },
            "openai": {
                "status": "active" if openai_key else "not_configured",
                "api_key_masked": mask_key(openai_key)
            }
        }
    }


@router.get("/{model_id}")
async def get_model_details(
    model_id: str,
    current_user: User = Depends(get_current_user)
):
    """
    Get details for specific model
    
    IMPORTANT: This endpoint must be LAST because it catches all paths
    """
    model = next(
        (m for m in AVAILABLE_MODELS if m["id"] == model_id),
        None
    )
    
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    
    return model
