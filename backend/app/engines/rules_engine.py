import re
from app.schemas.common import Evidence, RequirementItem

PATTERNS = [
    ("deadline", "timeline", r"\b(?:by|before|until|on)\s+(?:the\s+)?(?:\w+day|\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|\d{1,2}\s+\w+|tomorrow|today|next week|this week)\b"),
    ("budget", "budget", r"(?:₹|rs\.?\s*|inr\s*)\s?\d[\d,]*(?:\s?(?:k| lakh| lac))?|\b(?:budget|cost|price)\s*(?:is|of|:)?\s*(?:₹|rs\.?\s*)?\d[\d,]*(?:\s?k)?\b|\bunder\s+(?:₹|rs\.?\s*)\d[\d,]*(?:\s?k)?\b"),
    ("pages", "deliverable", r"\b\d+\s+(?:pages|screens|sections)\b"),
    ("platform", "constraint", r"\b(?:android|ios|both android and ios|wordpress|shopify|wix|webflow|react native|flutter)\b"),
    ("duration", "deliverable", r"\b\d+\s?(?:seconds?|secs?|minutes?|mins?)\b"),
]
VAGUE = ["quickly", "asap", "modern", "user-friendly", "affordable", "professional", "attractive", "fast"]

def detect_project_type(text: str, requested: str = "auto") -> str:
    if requested and requested != "auto":
        return requested if requested in {"website","mobile_app","logo","video","content_writing","general"} else "general"
    t=text.lower()
    checks=[("mobile_app",["mobile app","android app","ios app","iphone app"]),("website",["website","web site","landing page","web app"]),("logo",["logo","brand identity"]),("video",["video","reel","short film","animation"]),("content_writing",["blog","article","copywriting","content writing"])]
    for kind, terms in checks:
        if any(x in t for x in terms): return kind
    return "general"

def _make_item(idx: int, category: str, field: str, quote: str, value: str | None = None) -> RequirementItem:
    val=(value or quote).strip()
    return RequirementItem(id=f"req_{idx:03d}", category=category, field=field, value=val, status="confirmed", evidence=Evidence(quote=quote, source="original_request"), validation="pending", confidence=0.78)

def extract_with_rules(text: str, project_type: str) -> list[RequirementItem]:
    items=[]; seen=set()
    def add(category, field, quote, value=None):
        key=(field, quote.lower())
        if key not in seen:
            seen.add(key); items.append(_make_item(len(items)+1,category,field,quote,value))
    for field, category, pattern in PATTERNS:
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            q=m.group(0).strip(" .,!?:;")
            add(category,field,q)
    # Explicit exclusions and feature statements are captured as literal evidence.
    exclusion_spans=[]
    for m in re.finditer(r"\b(?:don't need|do not need|doesn't need|exclude|without|no need for)\b[^,.!?;\n]*", text, re.IGNORECASE):
        q=m.group(0).strip()
        exclusion_spans.append((m.start(),m.end()))
        add("constraint","explicit_exclusions",q)
    vague_words={"quickly","asap","modern","user-friendly","affordable","professional","attractive","fast"}
    for m in re.finditer(r"\b(?:include|needs?|need|must have|required|add)\b[^.!?\n]*", text, re.IGNORECASE):
        if any(start <= m.start() < end for start,end in exclusion_spans):
            continue
        q=m.group(0).strip()
        if len(q) >= 8:
            item_status="unclear" if any(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",q,re.IGNORECASE) for term in vague_words) else "confirmed"
            item=_make_item(len(items)+1,"feature","requested_features",q)
            item.status=item_status
            add_item_key=("requested_features",q.lower())
            if add_item_key not in seen:
                seen.add(add_item_key)
                items.append(item)
    # Brand/business names are not guessed; only phrases explicitly labelled.
    for m in re.finditer(r"\b(?:brand|business|company) name is\s+[^.!?\n]+", text, re.IGNORECASE):
        add("context","brand_name",m.group(0).strip())
    return items

def summarize(text: str, items: list[RequirementItem]) -> str:
    if not items:
        return "No requirements could be safely extracted using deterministic rules. Add detail or use the optional AI extraction engine."
    return f"Detected {len(items)} evidence-backed requirement(s). Review the open decisions before confirming the project scope."
