from app.schemas.common import ClarificationQuestion, GapItem, VagueTerm

def build_questions(gaps: list[GapItem], vague_terms: list[VagueTerm]) -> list[ClarificationQuestion]:
    questions=[]
    for gap in gaps:
        if gap.status == "settled":
            continue
        questions.append(ClarificationQuestion(id=f"q_{len(questions)+1:03d}",field=gap.field,question=f"{gap.label}: what should we confirm?",blocking=gap.blocking))
    for term in vague_terms:
        if any(q.field == term.category for q in questions):
            continue
        questions.append(ClarificationQuestion(id=f"q_{len(questions)+1:03d}",field=f"vague_{term.term.replace('-','_')}",question=term.question,blocking=term.category in {"timeline","budget"},options=term.alternatives))
    return questions
