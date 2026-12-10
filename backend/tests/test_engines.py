from fastapi.testclient import TestClient
from app.main import app
from app.engines.evidence_validator import validate_items
from app.engines.rules_engine import extract_with_rules
from app.engines.gap_detector import detect_gaps
from app.engines.vague_term_engine import detect_vague_terms
from app.engines.readiness_engine import calculate_readiness

client=TestClient(app)

def test_rule_extraction_has_verifiable_quote():
    text="I need a website with 4 pages and launch by Friday."
    items=extract_with_rules(text,"website")
    validate_items(text,items)
    assert any(x.field=="pages" and x.validation=="passed" for x in items)
    assert all(x.evidence.quote in text for x in items)

def test_vague_terms_detected():
    assert {x.term for x in detect_vague_terms("Make it modern and user-friendly")} == {"modern","user-friendly"}

def test_gap_pack_marks_missing_fields():
    gaps=detect_gaps("website",[])
    assert any(x.field=="budget" and x.status=="missing" and x.blocking for x in gaps)

def test_readiness_zero_when_all_missing():
    r=calculate_readiness(detect_gaps("website",[]))
    assert r.percentage==0

def test_health_endpoint():
    response=client.get("/health")
    assert response.status_code==200 and response.json()["status"]=="ok"

def test_analyze_rules_endpoint():
    response=client.post("/api/analyze",json={"text":"I need a website with 4 pages. Make it modern.","project_type":"website","mode":"rules"})
    assert response.status_code==200
    data=response.json()
    assert data["project_type"]=="website"
    assert any(x["field"]=="pages" for x in data["items"])
    assert any(x["term"]=="modern" for x in data["vague_terms"])
    assert data["brief"]["confirmed_requirements"]

def test_reply_merge_keeps_reply_quote():
    unresolved=[{"id":"req_001","category":"timeline","field":"deadline","value":"Not specified","status":"unclear","evidence":{"quote":"","source":"none"},"validation":"missing_evidence","blocking":True}]
    response=client.post("/api/reply/merge",json={"original_text":"I need a website.","reply_text":"Please deliver by Friday.","unresolved_items":unresolved})
    assert response.status_code==200
    data=response.json()
    assert len(data["updated_items"])==1
    assert data["updated_items"][0]["evidence"]["source"]=="client_reply"
    assert data["updated_items"][0]["evidence"]["quote"] in "Please deliver by Friday."

def test_brief_excludes_unverified_items():
    item={"id":"x","category":"feature","field":"feature","value":"made up","status":"confirmed","evidence":{"quote":"not in source","source":"original_request"},"validation":"passed","blocking":False}
    response=client.post("/api/brief/generate",json={"source_text":"The client asked for a website.","items":[item],"gaps":[],"project_type":"general"})
    assert response.status_code==200
    assert response.json()["confirmed_requirements"]==[]


def test_negated_feature_is_not_misclassified_as_requested_feature():
    text="I don't need payment integration, but I need a website with 4 pages."
    items=extract_with_rules(text,"website")
    assert any(x.field=="explicit_exclusions" and "payment integration" in x.value for x in items)
    assert not any(x.field=="requested_features" and "payment integration" in x.value for x in items)

def test_ai_mode_falls_back_without_api_credentials():
    response=client.post("/api/analyze",json={"text":"I need a website with 4 pages.","project_type":"website","mode":"ai"})
    assert response.status_code==200
    data=response.json()
    assert data["mode"]=="ml"
    assert data["warnings"]


def test_ml_classifier_predicts_unseen_preference_statement():
    from app.engines.ml_classifier import classify_statement
    prediction = classify_statement("I prefer a minimalist design.")
    assert prediction is not None
    assert prediction.label == "preference"

def test_ml_mode_adds_exact_quote_suggestions():
    response = client.post("/api/analyze", json={
        "text": "I prefer a minimalist design.",
        "project_type": "auto",
        "mode": "ml"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "ml"
    item = next(x for x in data["items"] if x["field"] == "design_preference")
    assert item["evidence"]["quote"] == "I prefer a minimalist design."
    assert item["validation"] == "passed"
    assert item["status"] == "unclear"

def test_health_reports_bundled_ml_model():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["ml_model_available"] is True


def test_default_analysis_mode_uses_bundled_ml():
    response = client.post("/api/analyze", json={
        "text": "I prefer a minimalist design."
    })
    assert response.status_code == 200
    assert response.json()["mode"] == "ml"
    assert any(x["field"] == "design_preference" for x in response.json()["items"])
