from app.schemas.common import RequirementItem

def validate_items(
    source_text: str,
    items: list[RequirementItem],
    source: str = "original_request",
) -> list[RequirementItem]:
    """Require both the evidence quote and displayed value to be source-traceable."""
    for item in items:
        quote = item.evidence.quote.strip()
        value = item.value.strip()

        if not quote:
            item.status = "unclear"
            item.validation = "missing_evidence"
            item.evidence.source = "none"
        elif quote not in source_text:
            item.status = "unclear"
            item.validation = "quote_not_found"
            item.evidence.source = "none"
        elif not value or value.casefold() not in source_text.casefold():
            # Do not allow a paraphrased or model-invented value to be presented
            # as a confirmed client statement, even if its supporting quote exists.
            item.status = "unclear"
            item.validation = "value_not_found"
            item.evidence.source = source
        else:
            item.validation = "passed"
            item.evidence.source = source
    return items

def confirmed_only(items: list[RequirementItem]) -> list[RequirementItem]:
    return [
        item for item in items
        if item.status == "confirmed"
        and item.validation == "passed"
        and item.evidence.quote
        and item.value
    ]
