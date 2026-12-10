import json
from pathlib import Path
from app.schemas.common import GapItem, RequirementItem
_DATA = Path(__file__).resolve().parents[1] / "data" / "decision_packs.json"
PACKS = json.loads(_DATA.read_text(encoding="utf-8"))

def detect_gaps(project_type: str, items: list[RequirementItem]) -> list[GapItem]:
    pack=PACKS.get(project_type, PACKS["general"])
    by_field={}
    for item in items:
        by_field.setdefault(item.field,[]).append(item)
    gaps=[]
    for entry in pack:
        matches=by_field.get(entry["field"],[])
        if not matches:
            status="missing"
        elif any(x.status == "confirmed" and x.validation == "passed" for x in matches):
            status="settled"
        else:
            status="unclear"
        gaps.append(GapItem(field=entry["field"],label=entry["label"],status=status,blocking=entry.get("blocking",False)))
    return gaps
