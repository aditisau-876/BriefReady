from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

Status = Literal["confirmed", "unclear", "missing"]
Tone = Literal["professional", "casual", "whatsapp", "hinglish"]
Language = Literal["English", "Hindi", "Hinglish"]
Mode = Literal["rules", "ml", "ai"]

class APIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Evidence(APIModel):
    quote: str = ""
    source: Literal["original_request", "client_reply", "none"] = "none"

class RequirementItem(APIModel):
    id: str
    category: str
    field: str
    value: str
    status: Status
    evidence: Evidence = Field(default_factory=Evidence)
    validation: Literal["pending", "passed", "missing_evidence", "quote_not_found", "value_not_found", "not_applicable"] = "pending"
    blocking: bool = False
    confidence: float | None = Field(default=None, ge=0, le=1)

class GapItem(APIModel):
    field: str
    label: str
    status: Literal["missing", "unclear", "settled"] = "missing"
    blocking: bool = False

class VagueTerm(APIModel):
    term: str
    category: str
    question: str
    alternatives: list[str] = Field(default_factory=list)

class ClarificationQuestion(APIModel):
    id: str
    field: str
    question: str
    blocking: bool = False
    options: list[str] = Field(default_factory=list)
    related_item_id: str | None = None

class Readiness(APIModel):
    settled: int = Field(default=0, ge=0)
    total: int = Field(default=0, ge=0)
    percentage: int = Field(default=0, ge=0, le=100)
    label: str = "Needs clarification"

class ErrorResponse(APIModel):
    detail: str
