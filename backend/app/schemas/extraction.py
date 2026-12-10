from pydantic import Field
from .common import APIModel, RequirementItem
class ExtractionResult(APIModel):
    project_type: str = "general"
    summary: str = ""
    items: list[RequirementItem] = Field(default_factory=list)
