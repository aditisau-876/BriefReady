from app.schemas.common import GapItem, Readiness

def calculate_readiness(gaps: list[GapItem]) -> Readiness:
    total=len(gaps); settled=sum(1 for g in gaps if g.status == "settled")
    pct=round(settled/total*100) if total else 100
    if pct >= 85: label="Ready to scope"
    elif pct >= 55: label="Nearly ready"
    else: label="Needs clarification"
    return Readiness(settled=settled,total=total,percentage=pct,label=label)
