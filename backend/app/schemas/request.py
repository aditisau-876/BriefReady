from pydantic import Field, field_validator
from .common import APIModel, Mode, Tone, Language

class AnalyzeRequest(APIModel):
    text: str = Field(min_length=1, max_length=100000)
    project_type: str = "auto"
    tone: Tone = "professional"
    language: Language = "English"
    mode: Mode = "ml"
    @field_validator("text")
    @classmethod
    def trim_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Request text cannot be empty.")
        return value

class GenerateBriefRequest(APIModel):
    source_text: str = ""
    items: list[dict] = Field(default_factory=list)
    gaps: list[dict] = Field(default_factory=list)
    project_type: str = "general"

class ReplyMergeRequest(APIModel):
    original_text: str = Field(min_length=1, max_length=100000)
    reply_text: str = Field(min_length=1, max_length=100000)
    unresolved_items: list[dict] = Field(default_factory=list)
    existing_items: list[dict] = Field(default_factory=list)
    tone: Tone = "professional"
    language: Language = "English"
    mode: Mode = "ml"
