import json
import re
from pathlib import Path
from app.schemas.common import VagueTerm
_DATA=Path(__file__).resolve().parents[1] / "data" / "vague_lexicon.json"
LEXICON=json.loads(_DATA.read_text(encoding="utf-8"))
def detect_vague_terms(text: str) -> list[VagueTerm]:
    found=[]; lower=text.lower()
    for term, data in LEXICON.items():
        if re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",lower):
            found.append(VagueTerm(term=term,category=data["category"],question=data["question"],alternatives=data["alternatives"]))
    return found
