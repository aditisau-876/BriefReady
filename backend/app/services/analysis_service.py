from app.engines.gap_detector import detect_gaps
from app.engines.conflict_detector import detect_scope_conflicts
from app.engines.question_engine import build_questions
from app.engines.readiness_engine import calculate_readiness
from app.engines.rules_engine import detect_project_type
from app.engines.vague_term_engine import detect_vague_terms
from app.schemas.brief import AnalyzeResponse
from app.services.brief_service import build_brief
from app.services.extraction_service import extract_requirements

async def analyze(text: str, project_type: str, mode: str) -> AnalyzeResponse:
    extraction,warnings=await extract_requirements(text,project_type,mode)
    kind=detect_project_type(text,project_type)
    gaps=detect_gaps(kind,extraction.items)
    vague=detect_vague_terms(text)
    questions=build_questions(gaps,vague)
    readiness=calculate_readiness(gaps)
    brief=build_brief(extraction.items,gaps,kind)
    effective_mode = mode
    if mode == "ai" and warnings:
        effective_mode = "ml"
    elif mode == "ml" and any("classifier is unavailable" in warning for warning in warnings):
        effective_mode = "rules"
    warnings.extend(detect_scope_conflicts(extraction.items))
    return AnalyzeResponse(project_type=kind,mode=effective_mode,summary=extraction.summary,items=extraction.items,gaps=gaps,vague_terms=vague,questions=questions,readiness=readiness,brief=brief,warnings=warnings)
