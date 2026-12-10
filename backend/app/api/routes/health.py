from fastapi import APIRouter
from app.core.config import get_settings
from app.engines.ml_classifier import model_status

router = APIRouter(tags=["health"])

@router.get("/health")
async def health():
    settings = get_settings()
    model = model_status()
    return {
        "status": "ok",
        "app": settings.app_name,
        "environment": settings.app_env,
        "ai_configured": bool(settings.ai_base_url and settings.ai_api_key and settings.ai_model),
        "ml_model_available": model["available"],
        "ml_model_labels": model["labels"],
        "default_mode": "ml",
    }
