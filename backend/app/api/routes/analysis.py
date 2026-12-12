import logging
from fastapi import APIRouter, HTTPException
from app.core.config import get_settings
from app.schemas.request import AnalyzeRequest, GenerateBriefRequest
from app.schemas.brief import AnalyzeResponse
from app.schemas.common import RequirementItem, GapItem
from app.services.analysis_service import analyze
from app.services.brief_service import build_brief
from app.engines.evidence_validator import validate_items
logger = logging.getLogger(__name__)
router=APIRouter(prefix="/api",tags=["analysis"])
def _check_size(text: str):
    limit=get_settings().max_input_chars
    if len(text)>limit: raise HTTPException(status_code=413,detail=f"Input is too long. Maximum is {limit} characters.")
@router.post("/analyze",response_model=AnalyzeResponse)
async def analyze_route(request: AnalyzeRequest):
    _check_size(request.text)
    try: return await analyze(request.text,request.project_type,request.mode)
    except Exception as exc:
        logger.exception("BriefReady analysis failed")
        raise HTTPException(status_code=500, detail="Analysis failed. Check the backend logs.") from exc
@router.post("/extract")
async def extract_route(request: AnalyzeRequest):
    _check_size(request.text)
    result=await analyze(request.text,request.project_type,request.mode)
    return {"project_type":result.project_type,"summary":result.summary,"items":result.items,"warnings":result.warnings}
@router.post("/brief/generate")
async def brief_route(request: GenerateBriefRequest):
    _check_size(request.source_text)
    try:
        items=[RequirementItem.model_validate(x) for x in request.items]
        gaps=[GapItem.model_validate(x) for x in request.gaps]
    except Exception as exc: raise HTTPException(status_code=422,detail="Invalid requirement or gap data.") from exc
    validate_items(request.source_text,items)
    return build_brief(items,gaps,request.project_type)
