from app.schemas.common import RequirementItem

def validate_items(source_text: str, items: list[RequirementItem], source: str = "original_request") -> list[RequirementItem]:
    for item in items:
        quote = item.evidence.quote.strip()
        if not quote:
            item.status = "unclear"
            item.validation = "missing_evidence"
            item.evidence.source = "none"
        elif quote not in source_text:
            item.status = "unclear"
            item.validation = "quote_not_found"
            item.evidence.source = "none"
        else:
            item.validation = "passed"
            item.evidence.source = source
    return items

def confirmed_only(items: list[RequirementItem]) -> list[RequirementItem]:
    return [x for x in items if x.status == "confirmed" and x.validation == "passed" and x.evidence.quote]
