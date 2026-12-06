"""AI analysis — the main demonstration view.

Case summary, both sides' statements and an evidence assessment on the left; the
applicable SLA clauses and the recommendation beside them; reasoning and limitations
below; the full case file (every evidence item, fact, clause and the raw prompt) at
the bottom. Reference labels are never read on this page; they live only in Reports.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

import streamlit as st

from frontend.components import theme
from frontend.components.assessment import evidence_assessment, party_statements
from frontend.components.run_settings import Settings
from backend.clause_matching.clause_retrieval import retrieve
from backend.clause_matching.sla_clauses import load_clauses
from backend.evidence_extraction.case_loader import evidence_items, get_case, load_cases
from backend.evidence_extraction.extractor import extract_facts
from backend.reasoning_engine.adjudicator import adjudicate, build_user_prompt

PRODUCT_SHORT = 34
CASE_KEY = "analysis_case"     # a case opened from New dispute or Case history (else a pilot case is picked)
AUTO_RUN_KEY = "analysis_auto_run"
HISTORY_KEY = "history"        # case_id -> last ruling made in this session


def kind_of(case: Dict[str, Any]) -> str:
    return "Damaged goods" if case.get("dispute_type") == "DAMAGED_GOODS" else "COD mismatch"


def case_title(case: Dict[str, Any]) -> str:
    product = (case.get("order", {}).get("product_name") or "").split(",")[0][:PRODUCT_SHORT]
    return product or kind_of(case)


def case_label(case: Dict[str, Any]) -> str:
    return f"{case['case_id']}  —  {kind_of(case)}, {case_title(case)}"


def filed_at(case: Dict[str, Any]) -> Optional[datetime]:
    times = [theme.parse_ts(i.get("timestamp_ist")) for i in case.get("customer_evidence", [])]
    times = [t for t in times if t]
    return min(times) if times else None


def open_case(case: Dict[str, Any], auto_run: bool = False) -> None:
    """Show `case` on the AI analysis page (call from a button callback)."""
    pilot_ids = {c["case_id"] for c in load_cases()}
    if case["case_id"] in pilot_ids and not case.get("_source"):
        st.session_state.pop(CASE_KEY, None)
        st.session_state["adj_case"] = case_label(case)
    else:
        st.session_state[CASE_KEY] = case
    st.session_state[AUTO_RUN_KEY] = auto_run
    st.session_state["page"] = "AI analysis"


def render(settings: Settings) -> None:
    opened = st.session_state.get(CASE_KEY)
    head, action = st.columns([4, 1.1], vertical_alignment="bottom")
    with head:
        theme.page_header("AI analysis", "Structured evaluation of the dispute: the evidence from both sides, the "
                                         "SLA clauses that apply, and an advisory recommendation that cites both.")
    if opened:
        source = opened.get("_source", "Opened case")
        st.caption(f"{source}: **{opened['case_id']}**. Switch back to the pilot set to pick another case.")
        if st.button("Back to pilot cases", key="back_to_pilot"):
            st.session_state.pop(CASE_KEY, None)
            st.rerun()
        case = opened
    else:
        cases = load_cases()
        labels = {case_label(c): c["case_id"] for c in cases}
        if st.session_state.get("adj_case") not in labels:
            st.session_state["adj_case"] = next(iter(labels))
        choice = st.selectbox("Dispute", list(labels), key="adj_case")
        case = get_case(labels[choice])
    render_case(case, settings, export_slot=action)


def _run(case: Dict[str, Any], settings: Settings):
    return adjudicate(case, model=settings.model, top_k=settings.top_k, prompt_style=settings.prompt_style,
                      retrieval=settings.retrieval, engine=settings.engine, guard=settings.guard,
                      min_confidence=settings.min_confidence)


def _record(case: Dict[str, Any], result, settings: Settings) -> None:
    st.session_state.setdefault(HISTORY_KEY, {})[case["case_id"]] = {
        "case": case, "result": result, "engine": settings.describe(), "ruled_at": datetime.now(),
    }


def _rule(case: Dict[str, Any], settings: Settings, key: str, n_items: int, n_facts: int, n_clauses: int):
    """Run the ruling, reporting each pipeline stage only once it has actually run."""
    with st.status("Running AI analysis…", expanded=True) as box:
        st.write(f"Read {n_items} evidence items from the customer, agent and delivery records.")
        st.write(f"Extracted {n_facts} source-linked facts.")
        st.write(f"Retrieved {n_clauses} SLA clauses ({settings.retrieval}, top {settings.top_k}).")
        st.write(f"Ruling with {settings.describe()}…")
        try:
            result = _run(case, settings)
        except Exception as exc:  # surfaced, never swallowed
            box.update(label="The analysis could not be completed", state="error")
            st.error(f"The ruling could not be produced: {exc}")
            return None
        st.write(f"Ruling returned in {result.latency_seconds:.1f} s.")
        box.update(label="Analysis complete", state="complete", expanded=False)
    st.session_state[key] = result
    _record(case, result, settings)
    return result


# ---------------------------------------------------------------- blocks

def _summary_card(case: Dict[str, Any], facts: Dict[str, Any], result) -> str:
    order = case.get("order", {})
    first = next((i for i in case.get("customer_evidence", []) if i.get("text")), {})
    text = " ".join(str(first.get("text", "")).split())
    desc = text if len(text) <= 300 else text[:300].rsplit(" ", 1)[0] + "…"
    status = theme.decision_badge(result.decision if result else None)
    kv = [("file", "Category", kind_of(case))]
    if order.get("product_name"):
        kv.append(("layers", "Product", order["product_name"]))
    kv.append(("chart", "Order value", theme.money(order.get("order_value_inr"))))
    if order.get("order_total_cod_inr") is not None:
        kv.append(("chart", "COD due", theme.money(order["order_total_cod_inr"])))
    if order.get("city"):
        kv.append(("home", "City", order["city"]))
    filed = filed_at(case)
    if filed:
        kv.append(("clock", "Filed", filed.strftime("%d %b %Y, %H:%M")))
    kvs = "".join(f'<span class="kv">{theme.icon(i, 16)}{theme.esc(k)}: <b>{theme.esc(v)}</b></span>' for i, k, v in kv)
    head = theme.card_header("Case summary", "file", right=f'<span class="tag">Case {theme.esc(case["case_id"])}</span> '
                                                           f'{status}')
    return (f'<div class="card">{head}<div class="desc">{theme.esc(desc)}</div><div class="kv-row">{kvs}</div>'
            f'<div style="margin-top:14px">{theme.timeline_html(case, facts)}</div></div>')


def _party_card(title: str, role: str, rows: List, partner: bool) -> str:
    items = "".join(f'<li>{theme.esc(text)} <code>{theme.esc(eid)} · {theme.esc(kind)}</code></li>'
                    for eid, kind, text in rows[:4]) or '<li>No statements on file.</li>'
    return (f'<div class="party{" partner" if partner else ""}"><div class="party-h">'
            f'{theme.icon("truck" if partner else "user", 20)}<b>{theme.esc(title)}</b>'
            f'<span class="tag">{theme.esc(role)}</span></div><ul>{items}</ul></div>')


def _assessment_card(groups: Dict[str, List]) -> str:
    spec = [("supporting", "Supporting evidence", "g-ok", "check", "None on file"),
            ("contradictions", "Contradictions", "g-warn", "alert", "No conflicting accounts"),
            ("missing", "Missing evidence", "g-bad", "x", "Nothing expected is missing")]
    blocks = []
    for key, title, cls, icon_name, empty in spec:
        items = groups[key]
        rows = "".join(f'<li>{theme.esc(text)}' + (f' <span>({theme.esc(", ".join(ids))})</span>' if ids else "")
                       + "</li>" for text, ids in items) or f'<li>{theme.esc(empty)}</li>'
        blocks.append(f'<div class="ev-group {cls}">{theme.icon(icon_name, 22)}<div><b>{theme.esc(title)} '
                      f'({len(items)})</b><ul>{rows}</ul></div></div>')
    head = theme.card_header("Evidence assessment", "layers", "Read from the extracted facts; nothing is "
                                                              "independently verified")
    return f'<div class="card">{head}{"".join(blocks)}</div>'


def _rules_card(clauses, result) -> str:
    library = load_clauses()
    if result is not None:
        ids = [result.primary_clause_id] + [c for c in result.supporting_clause_ids if c != result.primary_clause_id]
        sub = "Clauses the ruling relies on"
    else:
        ids = [c.clause_id for c in clauses[:4]]
        sub = "Top retrieved clauses — run the analysis to see which ones govern"
    rows = []
    for i, cid in enumerate(c for c in ids if c):
        clause = library.get(cid)
        text = theme.clause_body(clause.text) if clause else ""
        text = text if len(text) <= 190 else text[:190].rsplit(" ", 1)[0] + "…"
        tag = ' <span class="cl-tag">governing</span>' if result is not None and i == 0 else ""
        rows.append(f'<li><b class="cite">{theme.esc(cid)}</b>{tag} — {theme.esc(text)}</li>')
    return (f'<div class="card">{theme.card_header("Applicable rules", "scale", sub)}'
            f'<ul class="bullets rules">{"".join(rows)}</ul></div>')


def headline(result) -> str:
    resolution = theme.RESOLUTION_WORDS.get(result.resolution_type, result.resolution_type or "").lower()
    clause = f" under {result.primary_clause_id}" if result.primary_clause_id else ""
    if result.decision == "APPROVE":
        refund = f" of {theme.money(result.refund_amount_inr)}" if result.refund_amount_inr else ""
        return f"Approve the claim: {resolution}{refund}{clause}."
    if result.decision == "REJECT":
        return f"Reject the claim{clause}" + (f" ({resolution})." if resolution else ".")
    if result.decision == "ESCALATE":
        return f"Escalate to a human reviewer{clause}: the record cannot settle this case."
    return f"{result.decision}{clause}."


def needs_review(result) -> bool:
    check = result.cross_check or {}
    return result.decision == "ESCALATE" or bool(result.safeguard) or (bool(check) and not check.get("agrees"))


def _recommendation_body(result) -> None:
    style = theme.RULING.get(result.decision, {"ink": theme.MUTED})
    resolution = theme.RESOLUTION_WORDS.get(result.resolution_type, result.resolution_type or "—")
    refund = theme.money(result.refund_amount_inr) if result.refund_amount_inr else "—"
    conf = max(0.0, min(1.0, float(result.confidence or 0)))
    engine = "Rules engine" if result.engine == "rules" else result.model
    theme.md(f'<div class="rec-head">{theme.linkify_clauses(headline(result))}</div>'
             f'<div class="ruling-grid"><div><div class="rk">Decision</div><div class="rv" style="color:{style["ink"]}">'
             f'{theme.esc(theme.RULING.get(result.decision, {}).get("word", result.decision))}</div></div>'
             f'<div><div class="rk">Resolution</div><div class="rv">{theme.esc(resolution)}</div></div>'
             f'<div><div class="rk">Refund</div><div class="rv">{theme.esc(refund)}</div></div></div>'
             f'<div class="rk">Confidence · {conf:.0%} ({theme.esc(engine)})</div>'
             f'<div class="conf" style="margin-bottom:12px"><span style="width:{conf * 100:.0f}%;background:{style["ink"]}">'
             f'</span></div><div class="rk">Supporting clauses</div>{theme.chips(result.supporting_clause_ids)}'
             f'<div class="rk" style="margin-top:8px">Evidence relied on</div>{theme.chips(result.evidence_ids_used, "ev")}'
             f'<div class="rationale" style="margin-top:12px"><b>Main justification.</b> '
             f'{theme.linkify_clauses(result.rationale)}</div>')
    theme.cross_check(result)


def _reasoning_card(result) -> str:
    head = theme.card_header("Reasoning", "list", "How the decision was reached, step by step")
    if result is None:
        return f'<div class="card">{head}<div class="muted">Run the analysis to see the reasoning.</div></div>'
    if result.trace:
        steps = []
        for step in result.trace:
            clause = f'<span class="tc">{theme.esc(step.get("clause"))}</span> ' if step.get("clause") else ""
            steps.append(f'<li>{clause}{theme.esc(step.get("question"))}<small>{theme.esc(step.get("answer"))}</small></li>')
        note = ("The SLA decision procedure the rules engine followed." if result.engine == "rules"
                else "The model's own analysis steps.")
    else:
        import re
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", result.rationale.strip()) if s]
        steps = [f"<li>{theme.linkify_clauses(s)}</li>" for s in sentences]
        note = ("The model's rationale, one sentence per step. Choose the 'reasoning steps' prompt in Settings "
                "for a structured trace.")
    return f'<div class="card">{head}<div class="muted" style="margin-bottom:8px">{theme.esc(note)}</div>' \
           f'<ol class="numbered">{"".join(steps)}</ol></div>'


def limitations(result, groups: Dict[str, List]) -> List[str]:
    items = ["This recommendation is advisory. A support lead should confirm it before a refund or replacement "
             "is issued.",
             "It is based only on the records on file; nothing is checked with the courier or the customer.",
             "Photos are judged from their written descriptions; no image is inspected."]
    items += [f"Missing: {text[0].lower()}{text[1:]}." for text, _ in groups["missing"]]
    items += [f"Unresolved conflict: {text[0].lower()}{text[1:]}." for text, _ in groups["contradictions"]]
    if result is not None:
        if result.decision == "ESCALATE":
            items.append("The evidence does not settle the case, so a human reviewer must decide it.")
        check = result.cross_check or {}
        if check and not check.get("agrees"):
            items.append(f"The rules engine reaches a different decision ({check.get('rules_decision')}); a "
                         f"person should resolve the disagreement.")
        items += list(result.warnings)
        items.append("Confidence is the engine's own estimate, not a calibrated probability.")
    return items


def _limitations_card(result, groups) -> str:
    rows = "".join(f"<li>{theme.linkify_clauses(t)}</li>" for t in limitations(result, groups))
    return (f'<div class="card">{theme.card_header("Limitations", "info", "What this analysis cannot establish")}'
            f'<ul class="bullets">{rows}</ul></div>')


def report_markdown(case: Dict[str, Any], result, groups: Dict[str, List]) -> str:
    """Plain-text report of the analysis for download."""
    order = case.get("order", {})
    lines = [f"# Dispute analysis — {case['case_id']}", "",
             f"- Category: {kind_of(case)}", f"- Product: {order.get('product_name') or '—'}",
             f"- Order value: {theme.money(order.get('order_value_inr'))}",
             f"- Engine: {'Rules engine' if result.engine == 'rules' else result.model}",
             f"- Generated: {datetime.now():%d %b %Y %H:%M}", "",
             "## Recommendation (advisory — subject to human review)", "", headline(result), "",
             f"- Decision: {result.decision}",
             f"- Resolution: {theme.RESOLUTION_WORDS.get(result.resolution_type, result.resolution_type)}",
             f"- Refund: {theme.money(result.refund_amount_inr) if result.refund_amount_inr else '—'}",
             f"- Confidence: {float(result.confidence or 0):.0%}",
             f"- Governing clause: {result.primary_clause_id}",
             f"- Supporting clauses: {', '.join(result.supporting_clause_ids) or '—'}",
             f"- Evidence relied on: {', '.join(result.evidence_ids_used) or '—'}", "",
             "## Justification", "", result.rationale, "", "## Evidence assessment", ""]
    for key, title in (("supporting", "Supporting"), ("contradictions", "Contradictions"), ("missing", "Missing")):
        lines.append(f"**{title}**")
        lines += [f"- {text}" + (f" ({', '.join(ids)})" if ids else "") for text, ids in groups[key]] or ["- none"]
        lines.append("")
    if result.trace:
        lines += ["## Reasoning steps", ""]
        lines += [f"{i}. {s.get('clause', '')} {s.get('question', '')} — {s.get('answer', '')}"
                  for i, s in enumerate(result.trace, 1)]
        lines.append("")
    lines += ["## Limitations", ""] + [f"- {t}" for t in limitations(result, groups)]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- page

def render_case(case: Dict[str, Any], settings: Settings, export_slot=None) -> None:
    facts = extract_facts(case)
    fact_dict = facts.to_dict()
    clauses = retrieve(case, top_k=settings.top_k, method=settings.retrieval)
    items = evidence_items(case)
    groups = evidence_assessment(fact_dict, case.get("dispute_type", ""))
    sides = party_statements(case)
    result_key = f"ruling::{case['case_id']}::{settings.key}"
    result = st.session_state.get(result_key)

    if st.session_state.pop(AUTO_RUN_KEY, False) and result is None:
        result = _rule(case, settings, result_key, len(items), len(facts.facts), len(clauses))

    theme.stepper([("Case information", "Order and dispute details"),
                   ("Evidence", f"{len(items)} items from both sides"),
                   ("Facts and rules", f"{len(facts.facts)} facts · {len(clauses)} clauses"),
                   ("Analysis", "AI evaluation and recommendation")],
                  current=3, done=[0, 1, 2, 3] if result else [0, 1, 2])

    left, right = st.columns([1.55, 1], gap="medium")
    with left:
        theme.md(_summary_card(case, fact_dict, result))
        a, b = st.columns(2, gap="small")
        with a:
            theme.md(_party_card("Customer", "Claimant", sides["customer"], partner=False))
        with b:
            theme.md(_party_card("Delivery partner", "Respondent", sides["partner"], partner=True))
    with right:
        theme.md(_assessment_card(groups))

    st.write("")
    left, right = st.columns([1, 1.15], gap="medium")
    with left:
        theme.md(_rules_card(clauses, result))
    with right:
        with st.container(key="card_rec"):
            review = theme.badge("Human review required", "warn") if result is not None and needs_review(result) \
                else theme.badge("Advisory · subject to human review", "info")
            theme.md(theme.card_header("AI recommendation", "gavel", settings.describe(), right=review))
            label = "Run AI analysis" if result is None else "Run the analysis again"
            if st.button(label, type="primary" if result is None else "secondary", width="stretch",
                         key=f"run::{result_key}"):
                if _rule(case, settings, result_key, len(items), len(facts.facts), len(clauses)) is not None:
                    st.rerun()  # redraw every card (rules, reasoning, stepper) from the new ruling
            if result is None:
                theme.note("No recommendation yet. The engine sees the evidence, the extracted facts and the "
                           "retrieved clauses — never the reference label.")
            else:
                _recommendation_body(result)
                for warning in result.warnings:
                    st.warning(warning)

    left, right = st.columns([1, 1.15], gap="medium")
    with left:
        theme.md(_reasoning_card(result))
    with right:
        theme.md(_limitations_card(result, groups))

    if export_slot is not None and result is not None:
        export_slot.download_button("Export report", report_markdown(case, result, groups),
                                    file_name=f"{case['case_id']}_analysis.md", mime="text/markdown",
                                    icon=":material/download:", width="stretch", key=f"export::{result_key}")

    with st.expander("Full case file — every evidence item, fact, clause and the raw prompt"):
        cited = result.evidence_ids_used if result else []
        cited_clauses = result.cited_clause_ids if result else []
        tabs = st.tabs(["Evidence", f"Facts ({len(facts.facts)})", f"Clauses ({len(clauses)})", "Details"])
        with tabs[0]:
            for section, name in theme.SECTION_NAMES.items():
                group = [i for i in items if i["_section"] == section]
                if group:
                    theme.md(f'<div class="muted" style="margin:8px 0 4px 0">{name}</div>')
                    theme.md("".join(theme.evidence_card(i, cited) for i in group))
        with tabs[1]:
            st.caption("Read deterministically from the evidence text. Each fact names the evidence it came from.")
            theme.facts_table(facts.rows())
        with tabs[2]:
            st.caption("Ranked clauses plus the clauses every case needs: priority rules, the eligibility gate, "
                       "clauses whose condition an extracted fact triggers, and cross-references.")
            top = max((c.score for c in clauses), default=0.0)
            primary = result.primary_clause_id if result else ""
            theme.md("".join(theme.clause_card(c, cited_clauses, top, primary) for c in clauses))
        with tabs[3]:
            if settings.effective_engine == "llm":
                st.code(build_user_prompt(case, clauses, settings.prompt_style, facts), language="text")
            else:
                st.caption("The rules engine does not use a prompt. Its input is the extracted facts.")
            if result is not None:
                st.json(result.to_dict(), expanded=False)
                if result.raw_response:
                    st.code(result.raw_response, language="json")
