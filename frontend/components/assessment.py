"""Presentation-only views of a case for the AI analysis page.

Everything here is read from the case evidence and the extractor's facts; nothing is
inferred beyond them and no reference label is used. "Supporting" means evidence on
file that the adjudication can rest on, not evidence that has been independently verified.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

Item = Tuple[str, List[str]]  # (sentence, evidence ids)


def _v(facts: Dict[str, Any], key: str) -> Any:
    return (facts.get(key) or {}).get("value")


def _src(facts: Dict[str, Any], key: str) -> List[str]:
    return list((facts.get(key) or {}).get("sources") or [])


def _inr(value: Any) -> str:
    value = float(value)
    return f"₹{value:,.0f}" if value.is_integer() else f"₹{value:,.2f}"


def evidence_assessment(facts: Dict[str, Any], dispute_type: str) -> Dict[str, List[Item]]:
    """Sort the extracted facts into supporting evidence, contradictions and gaps."""
    supporting: List[Item] = []
    contradictions: List[Item] = []
    missing: List[Item] = []

    hours, window = _v(facts, "hours_to_report"), _v(facts, "reporting_window_h")
    if _v(facts, "within_window") is True and hours is not None and window:
        supporting.append((f"Reported {hours:.1f} h after delivery, inside the {window:.0f}-hour window",
                           _src(facts, "within_window")))

    if dispute_type == "DAMAGED_GOODS":
        pod = _v(facts, "pod_condition")
        reports_damage = _v(facts, "customer_reports_damage") is True
        if pod == "DAMAGED":
            supporting.append(("Delivery (PoD) photo shows a damaged package", _src(facts, "pod_condition")))
        if _v(facts, "damage_photo") is True:
            supporting.append(("Customer photo of the damage", _src(facts, "damage_photo")))
        if _v(facts, "unboxing_evidence") is True:
            supporting.append(("Unboxing photo or video", _src(facts, "unboxing_evidence")))
        if _v(facts, "hub_damage_exception") is True:
            supporting.append(("Hub or route damage exception logged", _src(facts, "hub_damage_exception")))
        if _v(facts, "agent_acknowledges_damage") is True:
            supporting.append(("Delivery agent acknowledges the damage", _src(facts, "agent_acknowledges_damage")))
        if _v(facts, "damage_description_specific") is True:
            detail = (facts.get("damage_description_specific") or {}).get("detail") or ""
            supporting.append((f"Specific damage description{f' ({detail})' if detail else ''}",
                               _src(facts, "damage_description_specific")))

        if reports_damage and pod == "INTACT":
            contradictions.append(("PoD photo shows an intact package; the customer reports damage",
                                   _src(facts, "pod_condition") + _src(facts, "customer_reports_damage")))
        if reports_damage and _v(facts, "agent_asserts_intact") is True:
            contradictions.append(("Agent says the package was intact; the customer reports damage",
                                   _src(facts, "agent_asserts_intact") + _src(facts, "customer_reports_damage")))

        if pod == "UNUSABLE":
            missing.append(("PoD photo is unusable for judging condition", _src(facts, "pod_condition")))
        elif pod in (None, "UNKNOWN"):
            missing.append(("No PoD photo that shows the package condition", _src(facts, "pod_condition")))
        if _v(facts, "unboxing_evidence") is not True:
            missing.append(("No unboxing video for a high-value order (₹5,000 or more)"
                            if _v(facts, "high_value") is True else "No unboxing photo or video", []))
        if _v(facts, "damage_photo") is not True:
            missing.append(("No customer photo of the damage", []))
        if reports_damage and _v(facts, "damage_description_specific") is False:
            missing.append(("Damage description does not say what broke and where",
                            _src(facts, "customer_reports_damage")))
    else:
        recorded = _v(facts, "recon_status") == "RECORDED"
        claimed, logged = _v(facts, "claimed_collected_inr"), _v(facts, "recon_amount_inr")
        agent = _v(facts, "agent_stated_amount_inr")
        if recorded and logged is not None:
            supporting.append((f"Reconciliation log records {_inr(logged)} collected", _src(facts, "recon_amount_inr")))
        if agent is not None:
            supporting.append((f"Delivery agent states {_inr(agent)} collected", _src(facts, "agent_stated_amount_inr")))
        if _v(facts, "customer_corroboration") is True:
            supporting.append(("Customer sent a payment photo or screenshot", _src(facts, "customer_corroboration")))

        if claimed is not None and recorded and logged is not None and abs(claimed - logged) > 0.5:
            contradictions.append((f"Customer says {_inr(claimed)} was collected; the log says {_inr(logged)}",
                                   _src(facts, "claimed_collected_inr") + _src(facts, "recon_amount_inr")))
        elif claimed is not None and agent is not None and abs(claimed - agent) > 0.5:
            contradictions.append((f"Customer says {_inr(claimed)} was collected; the agent says {_inr(agent)}",
                                   _src(facts, "claimed_collected_inr") + _src(facts, "agent_stated_amount_inr")))

        if not recorded:
            missing.append(("No cash reconciliation record for this delivery", _src(facts, "recon_status")))
        if _v(facts, "customer_corroboration") is not True:
            missing.append(("No payment photo or screenshot from the customer", []))
        if claimed is None:
            missing.append(("Customer does not state the amount paid", []))

    return {"supporting": supporting, "contradictions": contradictions, "missing": missing}


PARTY_TYPES = {"CHAT_MESSAGE": "Chat", "EMAIL": "Email", "PHOTO": "Photo", "AGENT_STATEMENT": "Statement",
               "POD": "Proof of delivery", "DELIVERY_LOG": "Delivery log", "RECONCILIATION_LOG": "Cash log"}


def party_statements(case: Dict[str, Any], limit: int = 220) -> Dict[str, List[Tuple[str, str, str]]]:
    """(evidence id, kind, text) for each side: the customer, and the delivery partner's records."""
    def clip(text: str) -> str:
        text = " ".join(str(text).split())
        return text if len(text) <= limit else text[:limit].rsplit(" ", 1)[0] + "…"

    def rows(items: List[Dict[str, Any]]) -> List[Tuple[str, str, str]]:
        out = []
        for item in items:
            text = item.get("photo_description") or item.get("text") or item.get("note") or ""
            if item.get("type") == "PHOTO" and item.get("photo_description"):
                text = f"Photo shows: {item['photo_description']}"
            if item.get("amount_collected_inr") is not None and not text:
                text = f"Amount recorded: {_inr(item['amount_collected_inr'])}"
            if text:
                kind = PARTY_TYPES.get(item.get("type", ""), str(item.get("type", "")).replace("_", " ").title())
                out.append((str(item.get("evidence_id", "")), kind, clip(text)))
        return out

    return {"customer": rows(case.get("customer_evidence", [])),
            "partner": rows(case.get("agent_evidence", []) + case.get("delivery_evidence", []))}
