from pydantic import Field
from .common import APIModel, RequirementItem, GapItem, VagueTerm, ClarificationQuestion, Readiness
class BriefContent(APIModel):
    title: str = "Project Brief"
    confirmed_requirements: list[RequirementItem] = Field(default_factory=list)
    to_be_confirmed: list[RequirementItem] = Field(default_factory=list)
    checklist: list[GapItem] = Field(default_factory=list)
class AnalyzeResponse(APIModel):
    success: bool = True
    project_type: str
    mode: str
    summary: str
    items: list[RequirementItem]
    gaps: list[GapItem]
    vague_terms: list[VagueTerm]
    questions: list[ClarificationQuestion]
    readiness: Readiness
    brief: BriefContent
    warnings: list[str] = Field(default_factory=list)
