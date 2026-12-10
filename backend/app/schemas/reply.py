from pydantic import Field
from .common import APIModel, RequirementItem
class ReplyMergeResponse(APIModel):
    success: bool = True
    updated_items: list[RequirementItem] = Field(default_factory=list)
    unchanged_items: list[dict] = Field(default_factory=list)
    change_log: list[dict] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
