from fastapi import APIRouter, HTTPException
from app.core.config import get_settings
from app.schemas.request import AnalyzeRequest
from app.services.extraction_service import extract_requirements

router = APIRouter(prefix="/api", tags=["extraction"])

@router.post("/extract")
async def extract(request: AnalyzeRequest):
    settings = get_settings()
    if len(request.text) > settings.max_input_chars:
        raise HTTPException(
            status_code=413,
            detail=f"Input is too long. Maximum is {settings.max_input_chars} characters.",
        )
    result, warnings = await extract_requirements(
        request.text, request.project_type, request.mode
    )
    return {
        "project_type": result.project_type,
        "summary": result.summary,
        "items": result.items,
        "warnings": warnings,
    }
