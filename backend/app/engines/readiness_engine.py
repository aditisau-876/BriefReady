from app.schemas.common import GapItem, Readiness

def calculate_readiness(gaps: list[GapItem]) -> Readiness:
    blocking = [gap for gap in gaps if gap.blocking]
    considered = blocking if blocking else gaps
    total = len(considered)
    settled = sum(1 for gap in considered if gap.status == "settled")
    percentage = round(settled / total * 100) if total else 100

    if percentage >= 85:
        label = "Ready to scope"
    elif percentage >= 55:
        label = "Nearly ready"
    else:
        label = "Needs clarification"

    return Readiness(settled=settled, total=total, percentage=percentage, label=label)
