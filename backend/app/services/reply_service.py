from app.engines.evidence_validator import validate_items
from app.engines.rules_engine import detect_project_type, extract_with_rules
from app.schemas.common import RequirementItem
from app.schemas.reply import ReplyMergeResponse

def merge_reply(original_text: str, reply_text: str, unresolved_items: list[dict]) -> ReplyMergeResponse:
    kind=detect_project_type(original_text,"auto")
    candidates=extract_with_rules(reply_text,kind)
    validate_items(reply_text,candidates,source="client_reply")
    updated=[]; unchanged=[]; changes=[]
    # Map by stable field when possible. Keep the reply quote as provenance.
    for raw in unresolved_items:
        try: old=RequirementItem.model_validate(raw)
        except Exception:
            unchanged.append({"item":raw,"reason":"Invalid unresolved item format"}); continue
        match=next((x for x in candidates if x.field==old.field and x.validation=="passed"),None)
        if match:
            match.id=old.id
            updated.append(match)
            changes.append({"item_id":old.id,"field":old.field,"before":old.value,"after":match.value,"source":"client_reply"})
        else:
            unchanged.append({"item":old.model_dump(),"reason":"No explicit matching answer found in the reply"})
    if not unresolved_items:
        updated=candidates
        changes=[{"item_id":x.id,"field":x.field,"after":x.value,"source":"client_reply"} for x in candidates]
    warnings=[]
    if not candidates: warnings.append("No explicit requirements could be extracted from this reply.")
    return ReplyMergeResponse(updated_items=updated,unchanged_items=unchanged,change_log=changes,warnings=warnings)
