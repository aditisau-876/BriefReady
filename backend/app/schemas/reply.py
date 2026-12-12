from pydantic import Field
from .common import APIModel, RequirementItem, GapItem, ClarificationQuestion, Readiness
from .brief import BriefContent

class ReplyMergeResponse(APIModel):
    success: bool = True
    updated_items: list[RequirementItem] = Field(default_factory=list)
    unchanged_items: list[dict] = Field(default_factory=list)
    change_log: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    # Refreshed analysis state so the frontend never displays a stale brief.
    items: list[RequirementItem] = Field(default_factory=list)
    gaps: list[GapItem] = Field(default_factory=list)
    questions: list[ClarificationQuestion] = Field(default_factory=list)
    readiness: Readiness = Field(default_factory=Readiness)
    brief: BriefContent = Field(default_factory=BriefContent)
