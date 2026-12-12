from app.engines.evidence_validator import validate_items
from app.engines.gap_detector import detect_gaps
from app.engines.question_engine import build_questions
from app.engines.readiness_engine import calculate_readiness
from app.engines.rules_engine import detect_project_type, extract_with_rules
from app.engines.vague_term_engine import detect_vague_terms
from app.schemas.common import RequirementItem
from app.schemas.reply import ReplyMergeResponse
from app.services.brief_service import build_brief

# Reply extraction and original gap packs use slightly different field names.
# These aliases are explicit and conservative; unrelated fields are never merged.
FIELD_ALIASES = {
    "deadline": {"deadline", "timeline"},
    "timeline": {"deadline", "timeline"},
    "pages": {"pages", "deliverable"},
    "deliverable": {"pages", "deliverable"},
    "budget": {"budget"},
    "platform": {"platform", "constraint"},
    "constraints": {"constraints", "constraint", "ml_constraint", "explicit_exclusions"},
    "target_audience": {"target_audience", "audience"},
    "audience": {"target_audience", "audience"},
    "content_owner": {"content_owner"},
    "visual_direction": {"visual_direction", "design_preference", "preference"},
    "design_direction": {"design_direction", "design_preference", "preference"},
    "style": {"style", "design_preference", "preference"},
    "colors": {"colors", "design_preference", "preference"},
    "functional_requirements": {"functional_requirements", "requested_features"},
    "core_features": {"core_features", "requested_features"},
    "backend_integrations": {"backend_integrations", "requested_features"},
    "deadline_or_launch": {"deadline", "timeline"},
    "explicit_exclusions": {"explicit_exclusions"},
}

def _compatible_fields(old_field: str) -> set[str]:
    return FIELD_ALIASES.get(old_field, {old_field})

def _canonical_gap_field(old_field: str, project_type: str) -> str:
    """Map classifier/rule field names onto the active decision-pack fields."""
    if old_field == "timeline":
        return "deadline"
    if old_field in {"requested_features", "core_features"}:
        return {
            "website": "functional_requirements",
            "mobile_app": "core_features",
            "general": "deliverables",
        }.get(project_type, old_field)
    if old_field in {"ml_constraint", "explicit_exclusions"} and project_type == "general":
        return "constraints"
    if old_field in {"design_preference", "preference"}:
        return {
            "website": "visual_direction",
            "mobile_app": "design_direction",
            "logo": "style",
            "video": "style",
            "content_writing": "tone",
        }.get(project_type, old_field)
    return old_field

def merge_reply(
    original_text: str,
    reply_text: str,
    unresolved_items: list[dict],
    existing_items: list[dict] | None = None,
) -> ReplyMergeResponse:
    kind = detect_project_type(original_text, "auto")
    candidates = extract_with_rules(reply_text, kind)
    validate_items(reply_text, candidates, source="client_reply")

    updated: list[RequirementItem] = []
    unchanged: list[dict] = []
    changes: list[dict] = []
    parsed_unresolved: list[RequirementItem] = []

    for raw in unresolved_items:
        try:
            parsed_unresolved.append(RequirementItem.model_validate(raw))
        except Exception:
            unchanged.append({"item": raw, "reason": "Invalid unresolved item format"})

    used_candidate_ids: set[str] = set()
    for old in parsed_unresolved:
        compatible = _compatible_fields(old.field)
        match = next(
            (
                candidate for candidate in candidates
                if candidate.id not in used_candidate_ids
                and candidate.field in compatible
                and candidate.validation == "passed"
                and candidate.status == "confirmed"
            ),
            None,
        )
        if match:
            used_candidate_ids.add(match.id)
            before = old.value
            match.id = old.id
            match.field = _canonical_gap_field(old.field, kind)
            updated.append(match)
            changes.append({
                "item_id": old.id,
                "field": old.field,
                "before": before,
                "after": match.value,
                "source": "client_reply",
                "evidence_quote": match.evidence.quote,
            })
        else:
            unchanged.append({
                "item": old.model_dump(),
                "reason": "No explicit, evidence-backed answer matching this decision was found.",
            })

    # Preserve existing confirmed items and replace only IDs answered by the reply.
    merged: list[RequirementItem] = []
    try:
        for raw in (existing_items or []):
            merged.append(RequirementItem.model_validate(raw))
    except Exception:
        merged = []

    updated_by_id = {item.id: item for item in updated}
    merged = [updated_by_id.get(item.id, item) for item in merged]
    existing_ids = {item.id for item in merged}
    for item in updated:
        if item.id not in existing_ids:
            merged.append(item)
            existing_ids.add(item.id)

    # Preserve every additional explicit fact in the reply, even when the same
    # reply also answers one or more existing open decisions. Previously these
    # new facts could be silently dropped whenever unresolved placeholders were
    # present in the request.
    merged_signatures = {
        (item.field, item.evidence.quote.casefold())
        for item in merged if item.evidence.quote
    }
    reply_number = 1
    for candidate in candidates:
        if candidate.id in used_candidate_ids:
            continue
        if candidate.validation != "passed" or candidate.status != "confirmed":
            continue
        signature = (candidate.field, candidate.evidence.quote.casefold())
        if signature in merged_signatures:
            continue
        candidate.id = f"reply_{len(merged) + reply_number:03d}"
        reply_number += 1
        merged.append(candidate)
        updated.append(candidate)
        merged_signatures.add(signature)
        changes.append({
            "item_id": candidate.id,
            "field": candidate.field,
            "after": candidate.value,
            "source": "client_reply",
            "evidence_quote": candidate.evidence.quote,
            "change_type": "new_information",
        })

    # If a gap placeholder was left unmatched only because an equivalent
    # extracted item was updated, remove that now-obsolete "unchanged" entry.
    updated_fields = {item.field for item in updated}
    filtered_unchanged = []
    for entry in unchanged:
        raw_item = entry.get("item") if isinstance(entry, dict) else None
        if isinstance(raw_item, dict) and raw_item.get("field") in updated_fields:
            continue
        filtered_unchanged.append(entry)
    unchanged = filtered_unchanged

    gaps = detect_gaps(kind, merged)
    vague = detect_vague_terms(original_text + "\n" + reply_text)
    questions = build_questions(gaps, vague)
    readiness = calculate_readiness(gaps)
    brief = build_brief(merged, gaps, kind)

    warnings = []
    if not candidates:
        warnings.append("No explicit requirements could be extracted from this reply.")
    if unchanged:
        warnings.append("Some decisions remain unresolved. Review the updated checklist.")
    return ReplyMergeResponse(
        updated_items=updated,
        unchanged_items=unchanged,
        change_log=changes,
        warnings=warnings,
        items=merged,
        gaps=gaps,
        questions=questions,
        readiness=readiness,
        brief=brief,
    )
