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
    # Explicit deterministic preference phrasing is safe to confirm when its quote passes.
    assert item["status"] == "confirmed"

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


def test_mobile_app_project_type_alias_is_recognized():
    from app.engines.rules_engine import detect_project_type
    assert detect_project_type("A mobile app", "app") == "mobile_app"

def test_rules_capture_common_exclusion_variants():
    text = "Please don't want a login system and avoid popups."
    items = extract_with_rules(text, "website")
    exclusions = [x.value.lower() for x in items if x.field == "explicit_exclusions"]
    assert any("login system" in x for x in exclusions)
    assert any("popups" in x for x in exclusions)

def test_reply_merge_refreshes_gap_state_after_deadline_answer():
    unresolved = [{
        "id": "gap_deadline", "category": "gap", "field": "deadline",
        "value": "Deadline not specified", "status": "missing",
        "evidence": {"quote": "", "source": "none"},
        "validation": "missing_evidence", "blocking": True
    }]
    response = client.post("/api/reply/merge", json={
        "original_text": "I need a website.",
        "reply_text": "Please deliver by Friday.",
        "unresolved_items": unresolved,
        "existing_items": []
    })
    assert response.status_code == 200
    data = response.json()
    assert any(x["field"] == "deadline" and x["status"] == "settled" for x in data["gaps"])
    assert data["updated_items"][0]["evidence"]["source"] == "client_reply"
    assert data["brief"]["confirmed_requirements"]

def test_reply_merge_returns_refreshed_analysis_collections():
    response = client.post("/api/reply/merge", json={
        "original_text": "I need a website.",
        "reply_text": "The budget is ₹20,000.",
        "unresolved_items": [],
        "existing_items": []
    })
    assert response.status_code == 200
    data = response.json()
    assert "gaps" in data and "readiness" in data and "brief" in data and "questions" in data

def test_extract_endpoint_supports_ml_mode():
    response = client.post("/api/extract", json={
        "text": "I prefer a minimalist design.",
        "mode": "ml"
    })
    assert response.status_code == 200
    assert "items" in response.json()


def test_readiness_counts_blocking_decisions_not_all_checklist_items():
    from app.schemas.common import GapItem
    from app.engines.readiness_engine import calculate_readiness
    result = calculate_readiness([
        GapItem(field="deadline", label="Deadline", status="settled", blocking=True),
        GapItem(field="budget", label="Budget", status="missing", blocking=True),
        GapItem(field="style", label="Style", status="missing", blocking=False),
    ])
    assert result.total == 2
    assert result.settled == 1
    assert result.percentage == 50

def test_reply_merge_maps_ml_timeline_field_to_deadline_gap():
    unresolved = [{
        "id": "ml_deadline", "category": "timeline", "field": "timeline",
        "value": "by next Friday", "status": "unclear",
        "evidence": {"quote": "by next Friday", "source": "original_request"},
        "validation": "passed", "blocking": True
    }, {
        "id": "gap_deadline", "category": "gap", "field": "deadline",
        "value": "Deadline not specified", "status": "missing",
        "evidence": {"quote": "", "source": "none"},
        "validation": "missing_evidence", "blocking": True
    }]
    response = client.post("/api/reply/merge", json={
        "original_text": "I need a website.",
        "reply_text": "Please deliver by Friday.",
        "unresolved_items": unresolved,
        "existing_items": [unresolved[0]]
    })
    assert response.status_code == 200
    data = response.json()
    assert any(x["field"] == "deadline" and x["status"] == "settled" for x in data["gaps"])
    assert not any(
        x.get("item", {}).get("id") == "gap_deadline"
        for x in data["unchanged_items"]
    )


def test_potential_scope_conflict_is_flagged_without_auto_resolving():
    response = client.post("/api/analyze", json={
        "text": "I need a login system. I do not need a login system.",
        "project_type": "website",
        "mode": "rules"
    })
    assert response.status_code == 200
    data = response.json()
    assert any("Potential scope conflict" in warning for warning in data["warnings"])
    # The conflict is surfaced for human clarification; it is not silently decided.
    assert any(item["field"] == "explicit_exclusions" for item in data["items"])


def test_rules_capture_explicit_preference_for_reply_merge():
    items = extract_with_rules("I prefer a minimalist design.", "website")
    assert any(x.field == "design_preference" and x.validation == "pending" for x in items)

def test_no_login_phrase_is_detected_as_exclusion():
    items = extract_with_rules("No login system is required.", "website")
    assert any(x.field == "explicit_exclusions" for x in items)


def test_website_feature_statement_settles_functionality_gap():
    text = "I need a website with a product catalogue."
    items = extract_with_rules(text, "website")
    validate_items(text, items)
    gaps = detect_gaps("website", items)
    functionality = next(g for g in gaps if g.field == "functional_requirements")
    assert functionality.status == "settled"


def test_website_page_gap_is_settled_by_deliverable_extraction():
    from app.engines.gap_detector import detect_gaps
    from app.engines.evidence_validator import validate_items
    text = "I need a website with 5 pages."
    items = extract_with_rules(text, "website")
    validate_items(text, items)
    gaps = detect_gaps("website", items)
    pages_gap = next(gap for gap in gaps if gap.field == "pages")
    assert pages_gap.status == "settled"


def test_reply_merge_keeps_new_facts_while_answering_an_open_gap():
    unresolved = [{
        "id": "gap_deadline", "category": "gap", "field": "deadline",
        "value": "Deadline not specified", "status": "missing",
        "evidence": {"quote": "", "source": "none"},
        "validation": "missing_evidence", "blocking": True,
    }]
    response = client.post("/api/reply/merge", json={
        "original_text": "I need a website.",
        "reply_text": "Please deliver by Friday. We need 5 pages.",
        "unresolved_items": unresolved,
        "existing_items": [],
    })
    assert response.status_code == 200
    data = response.json()
    assert any(item["field"] == "deadline" for item in data["items"])
    assert any(item["field"] == "pages" for item in data["items"])
    assert next(gap for gap in data["gaps"] if gap["field"] == "pages")["status"] == "settled"


def test_generic_constraint_does_not_settle_technology_platform_gap():
    from app.engines.evidence_validator import validate_items
    from app.engines.gap_detector import detect_gaps
    text = "I do not need a login system."
    items = extract_with_rules(text, "website")
    validate_items(text, items)
    gaps = detect_gaps("website", items)
    platform_gap = next(gap for gap in gaps if gap.field == "platform")
    assert platform_gap.status == "missing"
