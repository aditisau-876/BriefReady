import re
from app.schemas.common import RequirementItem

STOP_WORDS = {
    "the", "a", "an", "i", "we", "you", "they", "it", "is", "are", "be",
    "need", "needs", "want", "wants", "do", "does", "not", "dont", "don't",
    "doesnt", "doesn't", "should", "must", "have", "has", "to", "for",
    "and", "or", "with", "without", "please", "include", "add", "no",
}

def _terms(value: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-z0-9]+", value.casefold())
        if len(token) > 2 and token not in STOP_WORDS
    }

def detect_scope_conflicts(items: list[RequirementItem]) -> list[str]:
    """Flag possible request/exclusion overlap; never resolve the conflict automatically."""
    positive = [item for item in items if item.field in {"requested_features", "functional_requirements", "core_features"}]
    negative = [item for item in items if item.field == "explicit_exclusions"]
    warnings = []
    for requested in positive:
        requested_terms = _terms(requested.value)
        for excluded in negative:
            overlap = requested_terms.intersection(_terms(excluded.value))
            if overlap:
                concept = ", ".join(sorted(overlap))
                warnings.append(
                    "Potential scope conflict: one statement appears to request "
                    f"'{concept}' while another excludes it. Confirm with the client. "
                    f"Request evidence: “{requested.evidence.quote}” "
                    f"Exclusion evidence: “{excluded.evidence.quote}”"
                )
    return warnings
