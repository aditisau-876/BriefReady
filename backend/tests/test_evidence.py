from app.schemas.extraction import ExtractionResult
from app.services.extraction_service import validate_quotes


def test_exact_quote_passes():
    result = ExtractionResult.model_validate({
        "project_type": "website",
        "summary": "Bakery website",
        "items": [{
            "id": "req_1",
            "category": "context",
            "field": "business_type",
            "value": "Bakery",
            "status": "confirmed",
            "evidence": {"quote": "my bakery", "source": "original_request"}
        }]
    })
    checked = validate_quotes("I need a website for my bakery.", result)
    assert checked.items[0].validation == "passed"
    assert checked.items[0].status == "confirmed"


def test_fabricated_quote_is_downgraded():
    result = ExtractionResult.model_validate({
        "project_type": "website",
        "summary": "Website",
        "items": [{
            "id": "req_2",
            "category": "timeline",
            "field": "deadline",
            "value": "Within 3 days",
            "status": "confirmed",
            "evidence": {"quote": "deliver within 3 days", "source": "original_request"}
        }]
    })
    checked = validate_quotes("I need a website quickly.", result)
    assert checked.items[0].validation == "quote_not_found"
    assert checked.items[0].status == "unclear"


def test_empty_quote_is_downgraded():
    result = ExtractionResult.model_validate({
        "project_type": "general",
        "summary": "",
        "items": [{
            "id": "req_3",
            "category": "other",
            "field": "scope",
            "value": "Something",
            "status": "confirmed",
            "evidence": {"quote": "", "source": "none"}
        }]
    })
    checked = validate_quotes("Some text", result)
    assert checked.items[0].validation == "missing_evidence"
    assert checked.items[0].status == "unclear"


def test_paraphrased_value_is_not_confirmed_even_if_quote_exists():
    result = ExtractionResult.model_validate({
        "project_type": "website",
        "summary": "Website",
        "items": [{
            "id": "req_4",
            "category": "feature",
            "field": "requested_features",
            "value": "The client wants a complete online shop",
            "status": "confirmed",
            "evidence": {"quote": "I need a website.", "source": "original_request"}
        }]
    })
    checked = validate_quotes("I need a website.", result)
    assert checked.items[0].validation == "value_not_found"
    assert checked.items[0].status == "unclear"
