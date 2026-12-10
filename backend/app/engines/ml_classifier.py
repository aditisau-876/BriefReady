"""CPU-friendly BriefReady classifier loader.

The model suggests a statement category. It is not a generative model and does
not create facts. Every emitted quote is copied verbatim from the input.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

import joblib
import numpy as np

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "briefready_classifier.joblib"

@dataclass(frozen=True)
class Classification:
    label: str
    margin: float
    accepted: bool

@lru_cache(maxsize=1)
def load_model():
    """Load the bundled model once per worker. Return None if unavailable."""
    if not MODEL_PATH.is_file():
        return None
    try:
        return joblib.load(MODEL_PATH)
    except Exception:
        # A missing/incompatible artifact must not take down the Rules API.
        return None

def model_status() -> dict:
    model = load_model()
    return {
        "available": model is not None,
        "path": "app/models/briefready_classifier.joblib",
        "labels": list(getattr(model, "classes_", [])) if model is not None else [],
    }

def classify_statement(text: str) -> Optional[Classification]:
    """Classify one unseen statement, rejecting weak/out-of-domain predictions.

    LinearSVC decision scores are margins, NOT calibrated probabilities.
    The thresholds are conservative heuristics and must be tuned on a
    genuinely independent challenge set.
    """
    if not isinstance(text, str) or not text.strip():
        return None
    model = load_model()
    if model is None:
        return None
    cleaned = text.strip()
    try:
        predicted = str(model.predict([cleaned])[0])
        scores = np.asarray(model.decision_function([cleaned])).reshape(-1)
        if scores.size < 2:
            return None
        order = np.argsort(scores)
        top_index = int(order[-1])
        second_index = int(order[-2])
        top_score = float(scores[top_index])
        margin = top_score - float(scores[second_index])
        # Reject obviously out-of-domain/noisy text; still permit some
        # legitimate question statements whose SVC top score can be negative.
        accepted = top_score >= -0.25 and margin >= 0.15
        if not accepted:
            return None
        return Classification(label=predicted, margin=margin, accepted=True)
    except Exception:
        return None

def split_into_statements(text: str) -> list[str]:
    """Split on sentence/paragraph boundaries while preserving exact substrings."""
    import re
    parts = re.split(r"(?<=[.!?;])\s+|\n+|\s+(?:but|however|although|whereas)\s+", text.strip(), flags=re.IGNORECASE)
    return [part.strip() for part in parts if len(part.strip()) >= 5]
