from app.engines.ai_engine import generate_json
from app.engines.evidence_validator import validate_items
from app.engines.ml_classifier import classify_statement, split_into_statements
from app.engines.rules_engine import detect_project_type, extract_with_rules, summarize
from app.schemas.common import Evidence, RequirementItem
from app.schemas.extraction import ExtractionResult
from app.services.prompt_service import EXTRACTION_SYSTEM_PROMPT, build_extraction_user_prompt

# These categories describe client statements that can become brief entries.
# "question" is deliberately excluded: a question is not itself a requirement.
ML_FIELD_MAP = {
    "budget": ("budget", "budget"),
    "constraint": ("constraint", "ml_constraint"),
    "context": ("context", "context"),
    "deadline": ("timeline", "deadline"),
    "exclusion": ("constraint", "explicit_exclusions"),
    "feature": ("feature", "requested_features"),
    "preference": ("preference", "design_preference"),
    "vague": ("preference", "vague_quality"),
}

def _add_ml_suggestions(text: str, items: list[RequirementItem]) -> list[RequirementItem]:
    """Add exact-quote ML category suggestions without replacing rule findings."""
    seen = {(x.field, x.evidence.quote.casefold()) for x in items}
    next_id = len(items) + 1
    for statement in split_into_statements(text):
        prediction = classify_statement(statement)
        if prediction is None or prediction.label not in ML_FIELD_MAP:
            continue
        category, field = ML_FIELD_MAP[prediction.label]
        quote_key = (field, statement.casefold())
        if quote_key in seen:
            continue
        # Avoid duplicating a sentence already represented by a deterministic
        # extraction (e.g. a sentence containing a recognised page count).
        if any(
            x.evidence.quote
            and (x.evidence.quote.casefold() in statement.casefold()
                 or statement.casefold() in x.evidence.quote.casefold())
            for x in items
        ):
            continue
        # The classifier only suggests a category. Keep the item unresolved
        # until the user reviews it; exact quote validation still runs below.
        items.append(RequirementItem(
            id=f"ml_{next_id:03d}",
            category=category,
            field=field,
            value=statement,
            status="unclear",
            evidence=Evidence(quote=statement, source="original_request"),
            validation="pending",
            blocking=False,
            confidence=None,
        ))
        seen.add(quote_key)
        next_id += 1
    return items

async def extract_requirements(text: str, project_type: str, mode: str = "ml") -> tuple[ExtractionResult, list[str]]:
    detected = detect_project_type(text, project_type)
    warnings: list[str] = []

    if mode == "ai":
        try:
            raw = await generate_json(
                EXTRACTION_SYSTEM_PROMPT,
                build_extraction_user_prompt(text, detected),
            )
            result = ExtractionResult.model_validate(raw)
            validate_items(text, result.items)
            return result, warnings
        except Exception as exc:
            warnings.append(
                f"AI extraction unavailable; hybrid ML/rules mode was used instead ({type(exc).__name__})."
            )
            mode = "ml"

    items = extract_with_rules(text, detected)
    if mode == "ml":
        from app.engines.ml_classifier import model_status
        if model_status()["available"]:
            _add_ml_suggestions(text, items)
        else:
            warnings.append(
                "BriefReady classifier is unavailable; deterministic Rules extraction was used."
            )

    validate_items(text, items)
    summary = summarize(text, items)
    if mode == "ml":
        summary = (
            f"Hybrid analysis found {len(items)} evidence-checked item(s). "
            "ML-only category suggestions remain unconfirmed until reviewed."
        )
    return ExtractionResult(
        project_type=detected,
        summary=summary,
        items=items,
    ), warnings


def validate_quotes(source_text: str, result: ExtractionResult) -> ExtractionResult:
    """Validate every extracted quote against the original source text.

    Kept as a small public helper for tests and callers that work with an
    ExtractionResult object rather than a raw list of RequirementItem values.
    """
    validate_items(source_text, result.items)
    return result
