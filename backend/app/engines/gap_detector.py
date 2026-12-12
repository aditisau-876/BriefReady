import json
from pathlib import Path

from app.schemas.common import GapItem, RequirementItem

_DATA = Path(__file__).resolve().parents[1] / "data" / "decision_packs.json"
PACKS = json.loads(_DATA.read_text(encoding="utf-8"))

# Different extractors use different field names for the same decision.
# Normalize them before comparing extracted evidence with a decision pack.
FIELD_ALIASES = {
    "pages": {"pages", "deliverable", "required_pages"},
    "deadline": {"deadline", "timeline", "launch_date"},
    "budget": {"budget", "price", "cost"},
    "target_audience": {"target_audience", "audience"},
    "content_owner": {"content_owner", "content_provider"},
    "visual_direction": {"visual_direction", "design_preference", "preference", "style"},
    "design_direction": {"design_direction", "design_preference", "preference", "style"},
    "style": {"style", "design_preference", "preference", "visual_direction"},
    "colors": {"colors", "colour_scheme", "color_scheme", "design_preference"},
    "platform": {"platform", "technology"},
    "functional_requirements": {"functional_requirements", "requested_features", "core_features", "feature"},
    "core_features": {"core_features", "requested_features", "functional_requirements", "feature"},
    "backend_integrations": {"backend_integrations", "integrations", "requested_features"},
    "constraints": {"constraints", "constraint", "ml_constraint", "explicit_exclusions"},
    "brand_name": {"brand_name", "business_name"},
    "industry": {"industry", "business_type"},
    "usage": {"usage", "logo_usage"},
    "video_purpose": {"video_purpose", "purpose"},
    "duration": {"duration", "deliverable"},
    "format": {"format", "aspect_ratio"},
    "assets": {"assets", "content_owner"},
    "content_type": {"content_type", "deliverables", "deliverable"},
    "audience": {"audience", "target_audience"},
    "length": {"length", "word_count", "deliverable"},
    "tone": {"tone", "writing_tone", "design_preference", "preference"},
    "references": {"references", "reference_material"},
    "deliverables": {"deliverables", "deliverable", "requested_features"},
}


def _matches_pack_field(pack_field: str, item_field: str) -> bool:
    accepted = FIELD_ALIASES.get(pack_field, {pack_field})
    return item_field in accepted


def detect_gaps(project_type: str, items: list[RequirementItem]) -> list[GapItem]:
    pack = PACKS.get(project_type, PACKS["general"])
    gaps: list[GapItem] = []
    for entry in pack:
        matches = [item for item in items if _matches_pack_field(entry["field"], item.field)]
        if not matches:
            status = "missing"
        elif any(item.status == "confirmed" and item.validation == "passed" for item in matches):
            status = "settled"
        else:
            status = "unclear"
        gaps.append(GapItem(
            field=entry["field"],
            label=entry["label"],
            status=status,
            blocking=entry.get("blocking", False),
        ))
    return gaps
