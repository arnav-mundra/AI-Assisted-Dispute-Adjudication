"""The AI analysis page's evidence assessment is read only from extracted facts."""

from frontend.components.assessment import evidence_assessment, party_statements
from backend.evaluation.datasets import load_cases
from backend.evidence_extraction.case_loader import get_case
from backend.evidence_extraction.extractor import extract_facts


def _assess(case_id: str):
    case = get_case(case_id)
    return evidence_assessment(extract_facts(case).to_dict(), case["dispute_type"])


def test_blurry_pod_is_missing_and_corroboration_is_supporting():
    result = _assess("DG-005")
    assert any("unusable" in text for text, _ in result["missing"])
    assert any("exception" in text for text, _ in result["supporting"])
    assert any("AGENT-005" in ids for _, ids in result["supporting"])


def test_cod_amount_conflict_is_a_contradiction():
    result = _assess("COD-003")
    assert any("₹2,000" in text and "₹1,900" in text for text, _ in result["contradictions"])


def test_every_case_in_every_dataset_assesses_without_error():
    for name in ("pilot", "counterfactual", "heldout"):
        for case in load_cases(name):
            result = evidence_assessment(extract_facts(case).to_dict(), case["dispute_type"])
            assert set(result) == {"supporting", "contradictions", "missing"}
            sides = party_statements(case)
            assert sides["customer"], case["case_id"]
