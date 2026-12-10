from app.engines.evidence_validator import confirmed_only
from app.schemas.brief import BriefContent
from app.schemas.common import GapItem, RequirementItem

def build_brief(items: list[RequirementItem], gaps: list[GapItem], project_type: str) -> BriefContent:
    confirmed=confirmed_only(items)
    unresolved=[x for x in items if x not in confirmed]
    return BriefContent(title=f"{project_type.replace('_',' ').title()} Project Brief",confirmed_requirements=confirmed,to_be_confirmed=unresolved,checklist=gaps)
