from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.engines.ai_engine import AIConfigurationError, AIProviderError
from app.schemas.extraction import ExtractionResult
from app.schemas.request import AnalyzeRequest
from app.services.extraction_service import extract_requirements

router = APIRouter(prefix="/api", tags=["extraction"])


@router.post("/extract", response_model=ExtractionResult)
async def extract(request: AnalyzeRequest):
    settings = get_settings()
    if len(request.text) > settings.max_input_chars:
        raise HTTPException(
            status_code=413,
            detail=f"Input is too long. Maximum is {settings.max_input_chars} characters.",
        )

    if request.mode != "ai":
        raise HTTPException(
            status_code=501,
            detail="Rules-only extraction is being implemented in the next backend step.",
        )

    try:
        return await extract_requirements(request.text, request.project_type)
    except AIConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AIProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        # Do not expose provider response bodies or internal stack traces.
        raise HTTPException(
            status_code=502,
            detail="Extraction failed. Check the AI provider configuration and response format.",
        ) from exc
