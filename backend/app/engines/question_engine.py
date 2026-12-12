from app.schemas.common import ClarificationQuestion, GapItem, VagueTerm

RELATED_GAP_FIELDS = {
    "timeline": {"deadline"},
    "budget": {"budget"},
    "design": {"visual_direction", "design_direction", "style", "colors", "tone"},
    "usability": {"functional_requirements", "core_features"},
    "performance": {"constraints", "platform"},
    "technical": {"constraints", "platform", "backend_integrations"},
    "quality": {"functional_requirements", "deliverables"},
}

def build_questions(gaps: list[GapItem], vague_terms: list[VagueTerm]) -> list[ClarificationQuestion]:
    questions = []
    open_fields = set()
    for gap in gaps:
        if gap.status == "settled":
            continue
        open_fields.add(gap.field)
        questions.append(ClarificationQuestion(
            id=f"q_{len(questions)+1:03d}",
            field=gap.field,
            question=f"{gap.label}: what should we confirm?",
            blocking=gap.blocking,
        ))

    for term in vague_terms:
        related_fields = RELATED_GAP_FIELDS.get(term.category, set())
        if related_fields.intersection(open_fields):
            continue
        questions.append(ClarificationQuestion(
            id=f"q_{len(questions)+1:03d}",
            field=f"vague_{term.term.replace('-', '_')}",
            question=term.question,
            blocking=term.category in {"timeline", "budget"},
            options=term.alternatives,
        ))
    return questions
