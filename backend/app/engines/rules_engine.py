import re
from app.schemas.common import Evidence, RequirementItem

# Deterministic patterns intentionally capture only literal spans from the source.
PATTERNS = [
    ("deadline", "timeline", r"\b(?:by|before|until|on|due\s+on|launch(?:ing)?\s+on)\s+(?:the\s+)?(?:\w+day|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+\w+|tomorrow|today|next week|this week|next month)\b"),
    ("budget", "budget", r"(?:₹|rs\.?\s*|inr\s*)\s?\d[\d,]*(?:\s?(?:k|thousand|lakh|lac))?|\b(?:budget|cost|price)\s*(?:is|of|:)?\s*(?:₹|rs\.?\s*)?\d[\d,]*(?:\s?(?:k|thousand|lakh|lac))?\b|\bunder\s+(?:₹|rs\.?\s*)?\d[\d,]*(?:\s?k)?\b"),
    ("pages", "deliverable", r"\b\d+\s+(?:pages|screens|sections)\b"),
    ("platform", "constraint", r"\b(?:android|ios|iOS|both android and ios|wordpress|shopify|wix|webflow|react native|flutter)\b"),
    ("duration", "deliverable", r"\b\d+\s?(?:seconds?|secs?|minutes?|mins?|hours?)\b"),
]
VAGUE = ["quickly", "asap", "modern", "user-friendly", "affordable", "professional", "attractive", "fast", "premium", "easy", "simple"]

PROJECT_ALIASES = {
    "app": "mobile_app",
    "mobile": "mobile_app",
    "mobile_app": "mobile_app",
    "web": "website",
    "web_app": "website",
    "brand": "logo",
    "branding": "logo",
    "content": "content_writing",
}

def detect_project_type(text: str, requested: str = "auto") -> str:
    allowed = {"website", "mobile_app", "logo", "video", "content_writing", "general"}
    if requested and requested != "auto":
        normalized = PROJECT_ALIASES.get(requested, requested)
        return normalized if normalized in allowed else "general"
    t = text.lower()
    checks = [
        ("mobile_app", ["mobile app", "android app", "ios app", "iphone app", "mobile application"]),
        ("website", ["website", "web site", "landing page", "web app"]),
        ("logo", ["logo", "brand identity", "branding"]),
        ("video", ["video", "reel", "short film", "animation"]),
        ("content_writing", ["blog", "article", "copywriting", "content writing"]),
    ]
    for kind, terms in checks:
        if any(x in t for x in terms):
            return kind
    return "general"

def _make_item(idx: int, category: str, field: str, quote: str, value: str | None = None) -> RequirementItem:
    val = (value or quote).strip()
    return RequirementItem(
        id=f"req_{idx:03d}", category=category, field=field, value=val,
        status="confirmed", evidence=Evidence(quote=quote, source="original_request"),
        validation="pending", confidence=0.78,
    )

def extract_with_rules(text: str, project_type: str) -> list[RequirementItem]:
    items: list[RequirementItem] = []
    seen: set[tuple[str, str]] = set()

    def add(category: str, field: str, quote: str, value: str | None = None, status: str = "confirmed"):
        quote = quote.strip()
        key = (field, quote.casefold())
        if quote and key not in seen:
            seen.add(key)
            item = _make_item(len(items) + 1, category, field, quote, value)
            item.status = status
            items.append(item)

    for field, category, pattern in PATTERNS:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            quote = match.group(0).strip(" .,!?:;")
            add(category, field, quote)

    # Capture explicit exclusions, including common conversational variants.
    exclusion_pattern = (
        r"\b(?:"
        r"don't need|do not need|doesn't need|does not need|"
        r"don't want|do not want|doesn't want|does not want|"
        r"shouldn't include|should not include|must not include|don't include|do not include|doesn't include|does not include|"
        r"exclude|excluding|without|no need for|avoid|not required|"
        r"not necessary|leave out|skip|"
        r"no\s+(?:login|registration|sign[\s-]?up|payment|checkout|ads?|popups?|notifications?|tracking|subscription|chat|search|database|backend|animations?)"
        r")\b[^,.!?;\n]*"
    )
    exclusion_spans = []
    for match in re.finditer(exclusion_pattern, text, re.IGNORECASE):
        quote = match.group(0).strip()
        exclusion_spans.append((match.start(), match.end()))
        add("exclusion", "explicit_exclusions", quote)

    # Feature phrases are retained as whole source spans. Do not treat text
    # inside a negated/excluded span as a positive feature.
    feature_pattern = r"\b(?:include|needs?|need|must have|required|add|would like|want|should have|has to have)\b[^.!?\n]*"
    for match in re.finditer(feature_pattern, text, re.IGNORECASE):
        if any(start <= match.start() < end for start, end in exclusion_spans):
            continue
        quote = match.group(0).strip()
        if len(quote) < 8:
            continue
        vague_in_quote = any(
            re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", quote, re.IGNORECASE)
            for term in VAGUE
        )
        feature_field = {
            "website": "functional_requirements",
            "mobile_app": "core_features",
        }.get(project_type, "requested_features")
        add("feature", feature_field, quote, status="unclear" if vague_in_quote else "confirmed")

    # Capture explicit subjective choices for Reply Merge and evidence tracking.
    preference_patterns = [
        r"\b(?:i|we) prefer\b[^.!?\n]*[.!?]?",
        r"\b(?:my|our) preference is\b[^.!?\n]*[.!?]?",
        r"\b(?:colour|color) scheme (?:should be|is|will be)\b[^.!?\n]*[.!?]?",
    ]
    for pattern in preference_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            add("preference", "design_preference", match.group(0).strip())

    # Capture explicit audience/content ownership statements, not inferred context.
    context_patterns = [
        ("target_audience", r"\btarget audience is\s+[^.!?\n]+"),
        ("content_owner", r"\b(?:we|our team|the client) will provide\s+(?:all\s+)?(?:text|copy|content|images|assets)[^.!?\n]*"),
        ("content_owner", r"\bcontent will be provided by\s+[^.!?\n]+"),
    ]
    for field, pattern in context_patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            add("context", field, match.group(0).strip())

    # Only explicitly labelled names are captured; no entity inference.
    for match in re.finditer(r"\b(?:brand|business|company) name is\s+[^.!?\n]+", text, re.IGNORECASE):
        add("context", "brand_name", match.group(0).strip())

    return items

def summarize(text: str, items: list[RequirementItem]) -> str:
    if not items:
        return "No requirements could be safely extracted using deterministic rules. Add detail or use the optional ML classifier for category suggestions."
    confirmed = sum(1 for item in items if item.status == "confirmed")
    unresolved = len(items) - confirmed
    return (
        f"Detected {len(items)} evidence-backed item(s): {confirmed} confirmed by deterministic rules "
        f"and {unresolved} requiring review. Check open decisions before confirming project scope."
    )
