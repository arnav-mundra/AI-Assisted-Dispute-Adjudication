"""New dispute — enter a case the way a support agent receives it, in five guided steps.

The customer's own message is the primary input; amounts, damage type and location,
and unboxing statements are read out of it by the evidence extractor, exactly as for
the pilot cases. The form only asks for what a support agent would look up in their
systems (PoD, logs, order value). The finished case opens on the AI analysis page.
"""

from typing import Any, Dict

import streamlit as st

from frontend.components import theme
from frontend.screens import analysis_page
from frontend.components.run_settings import Settings
from backend.evidence_extraction.extractor import claimed_amount
from backend.evidence_extraction.manual_case import COD_MISMATCH, DAMAGED_GOODS, build_manual_case

STEPS = [("Case information", "Type, order, timing"), ("Submit arguments", "Both sides' statements"),
         ("Evidence on record", "PoD, logs, media"), ("Review submission", "Check before running"),
         ("Run AI analysis", "Rule on the case")]
POD_OPTIONS = ["Shows intact", "Shows damage", "Blurry / unusable"]

DEFAULTS: Dict[str, Any] = {
    "nd_step": 0, "nd_kind": "Damaged goods", "nd_hours": 8.0, "nd_value": 2499.0, "nd_total": 1500.0,
    "nd_narrative": "", "nd_agent": "", "nd_pod": "Shows intact", "nd_prior": 0, "nd_unboxing": False,
    "nd_unboxing_desc": "", "nd_note": "", "nd_claimed": 0.0, "nd_recon": True, "nd_recon_amount": 1500.0,
    "nd_recon_note": "",
}

EXAMPLES = {
    "Damaged goods": {
        "Crushed box, cracked lamp": dict(
            nd_narrative="Got my order this morning. The box was squashed on one corner and the glass shade of "
                         "the lamp has a crack running down the left side. Photo attached.",
            nd_agent="Left it with the customer at the door, did not check the box.",
            nd_hours=6.0, nd_value=2899.0, nd_pod="Shows damage", nd_unboxing=False, nd_note="", nd_prior=0),
        "Expensive phone, no unboxing video": dict(
            nd_narrative="The phone I ordered has a dead pixel line across the top of the screen. The outer box "
                         "looked perfect. I didn't record an unboxing video.",
            nd_agent="Box sealed, handed over with OTP.",
            nd_hours=20.0, nd_value=18999.0, nd_pod="Shows intact", nd_unboxing=False, nd_note="", nd_prior=0),
    },
    "COD mismatch": {
        "Overcharged ₹300": dict(
            nd_narrative="My invoice says 1,200 but the delivery person took ₹1,500 cash and said there was a "
                         "COD fee. Please refund the extra.",
            nd_agent="", nd_hours=3.0, nd_total=1200.0, nd_recon=True, nd_recon_amount=1500.0, nd_recon_note=""),
        "Log missing after outage": dict(
            nd_narrative="Invoice total was 2,640 but the agent collected 2,700 from me yesterday evening.",
            nd_agent="", nd_hours=14.0, nd_total=2640.0, nd_recon=False, nd_recon_amount=0.0,
            nd_recon_note="No entry — cash reconciliation system outage on this route."),
    },
}


def _state() -> Any:
    s = st.session_state
    for key, value in DEFAULTS.items():
        s.setdefault(key, value)
        s[key] = s[key]  # keep values of widgets that are not drawn on the current step
    return s


def _go(step: int) -> None:
    st.session_state["nd_step"] = step


def _load_example(values: Dict[str, Any]) -> None:
    st.session_state.update(values)


def _reset() -> None:
    for key, value in DEFAULTS.items():
        st.session_state[key] = value


def _dispute_type(s) -> str:
    return DAMAGED_GOODS if s["nd_kind"] == "Damaged goods" else COD_MISMATCH


def _build(s) -> Dict[str, Any]:
    """Assemble the case from the entered fields (raises ValueError on invalid input)."""
    if _dispute_type(s) == DAMAGED_GOODS:
        fields = dict(order_value_inr=s["nd_value"], pod_shows_damage=s["nd_pod"] == "Shows damage",
                      pod_unusable=s["nd_pod"].startswith("Blurry"), unboxing_evidence=s["nd_unboxing"],
                      unboxing_description=s["nd_unboxing_desc"], prior_claims_90d=int(s["nd_prior"]),
                      delivery_note=s["nd_note"])
    else:
        fields = dict(order_value_inr=s["nd_total"], order_total_cod_inr=s["nd_total"],
                      claimed_amount_inr=s["nd_claimed"] or None, reconciliation_available=s["nd_recon"],
                      reconciliation_amount_inr=s["nd_recon_amount"] if s["nd_recon"] else None,
                      reconciliation_note=s["nd_recon_note"])
    return build_manual_case(dispute_type=_dispute_type(s), customer_narrative=s["nd_narrative"],
                             hours_since_pod=s["nd_hours"], agent_statement=s["nd_agent"], **fields)


def _nav(step: int, can_continue: bool = True, hint: str = "") -> None:
    st.write("")
    back, gap, nxt = st.columns([1, 2.4, 1.2])
    if step > 0:
        back.button("Back", icon=":material/arrow_back:", on_click=_go, args=(step - 1,), width="stretch",
                    key=f"nd_back_{step}")
    else:
        back.button("Start over", icon=":material/restart_alt:", on_click=_reset, width="stretch", key="nd_reset")
    if hint:
        gap.caption(hint)
    nxt.button("Continue", icon=":material/arrow_forward:", type="primary", on_click=_go, args=(step + 1,),
               disabled=not can_continue, width="stretch", key=f"nd_next_{step}")


def _step_case(s) -> None:
    with st.container(key="card_nd_case"):
        theme.md(theme.card_header("Case information", "file", "The basic details of the dispute"))
        st.radio("Dispute category", ["Damaged goods", "COD mismatch"], horizontal=True, key="nd_kind")
        cols = st.columns(len(EXAMPLES[s["nd_kind"]]) + 1, vertical_alignment="center")
        cols[0].caption("Or start from an example")
        for col, (name, values) in zip(cols[1:], EXAMPLES[s["nd_kind"]].items()):
            col.button(name, width="stretch", key=f"ex::{name}", on_click=_load_example, args=(values,))
        a, b = st.columns(2)
        with a:
            if _dispute_type(s) == DAMAGED_GOODS:
                st.number_input("Order value (₹)", 0.0, 500000.0, step=100.0, key="nd_value")
            else:
                st.number_input("Invoice total (₹)", 0.0, 500000.0, step=10.0, key="nd_total")
        with b:
            st.slider("Hours between delivery and the customer's first message", 0.0, 240.0, step=0.5,
                      key="nd_hours")
    _nav(0)


def _step_arguments(s) -> None:
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(key="card_nd_claimant"):
            theme.md(theme.card_header("Customer's message (claimant)", "user",
                                       "What the customer wrote to support, in their own words"))
            example = ("The box was crushed and the ceramic base is cracked across the rim…"
                       if _dispute_type(s) == DAMAGED_GOODS else
                       "The invoice for my order was ₹1,500 but the agent collected ₹1,700 in cash…")
            st.text_area("Customer's message", height=170, max_chars=2000, placeholder=example,
                         key="nd_narrative", label_visibility="collapsed")
    with b:
        with st.container(key="card_nd_respondent"):
            theme.md(theme.card_header("Delivery agent's statement (respondent)", "truck",
                                       "Optional — the agent's account from the partner helpdesk"))
            st.text_area("Delivery agent's statement", height=170, max_chars=2000, key="nd_agent",
                         placeholder="Handed over at the door with OTP; the box looked fine…",
                         label_visibility="collapsed")
    if _dispute_type(s) == COD_MISMATCH and s["nd_narrative"].strip():
        read = claimed_amount(s["nd_narrative"], s["nd_total"])
        st.caption(f"Amount the extractor reads from this message: "
                   f"{theme.money(read) if read is not None else 'none stated'}.")
    ready = bool(s["nd_narrative"].strip())
    _nav(1, ready, "" if ready else "Enter the customer's message to continue.")


def _step_evidence(s) -> None:
    with st.container(key="card_nd_evidence"):
        theme.md(theme.card_header("Evidence on record", "layers",
                                   "What the delivery and payment systems hold for this order"))
        a, b = st.columns(2, gap="large")
        if _dispute_type(s) == DAMAGED_GOODS:
            with a:
                st.radio("Delivery (PoD) photo", POD_OPTIONS, horizontal=True, key="nd_pod")
                st.number_input("Prior damage claims by this customer (90 days)", 0, 20, key="nd_prior")
            with b:
                st.checkbox("Customer sent an unboxing photo or video", key="nd_unboxing")
                st.text_input("What the unboxing media shows (optional)", key="nd_unboxing_desc",
                              disabled=not s["nd_unboxing"])
                st.text_input("Delivery or hub log note (optional)", key="nd_note",
                              placeholder="Hub exception: wet consignments, batch flagged")
        else:
            with a:
                st.number_input("Amount customer says was taken (₹, 0 = read from the message)", 0.0, 500000.0,
                                step=10.0, key="nd_claimed")
                st.checkbox("Cash reconciliation log has an entry", key="nd_recon")
            with b:
                st.number_input("Amount in the reconciliation log (₹)", 0.0, 500000.0, step=10.0,
                                key="nd_recon_amount", disabled=not s["nd_recon"])
                st.text_input("Reconciliation note (optional)", key="nd_recon_note")
    _nav(2)


def _review_rows(s) -> Dict[str, list]:
    damaged = _dispute_type(s) == DAMAGED_GOODS
    info = [("Category", s["nd_kind"]),
            ("Order value" if damaged else "Invoice total", theme.money(s["nd_value"] if damaged else s["nd_total"])),
            ("Reported after delivery", f"{s['nd_hours']:.1f} hours")]
    args = [("Customer", s["nd_narrative"].strip() or "—"), ("Delivery agent", s["nd_agent"].strip() or "—")]
    if damaged:
        ev = [("PoD photo", s["nd_pod"]), ("Unboxing media", "Yes" if s["nd_unboxing"] else "No"),
              ("Prior claims (90 days)", str(s["nd_prior"])), ("Hub log note", s["nd_note"] or "—")]
    else:
        ev = [("Amount customer says was taken", theme.money(s["nd_claimed"]) if s["nd_claimed"] else "read from message"),
              ("Reconciliation log", theme.money(s["nd_recon_amount"]) if s["nd_recon"] else "no entry"),
              ("Reconciliation note", s["nd_recon_note"] or "—")]
    return {"info": info, "args": args, "ev": ev}


def _step_review(s) -> None:
    rows = _review_rows(s)
    sections = [("Case information", "file", "info", 0), ("Arguments", "user", "args", 1),
                ("Evidence on record", "layers", "ev", 2)]
    for title, icon_name, key, step in sections:
        with st.container(key=f"card_nd_review_{key}"):
            head, edit = st.columns([5, 1], vertical_alignment="center")
            head.markdown(theme.card_header(title, icon_name), unsafe_allow_html=True)
            edit.button("Edit", icon=":material/edit:", on_click=_go, args=(step,), key=f"nd_edit_{key}",
                        width="stretch")
            body = "".join(f'<div class="kv" style="margin:6px 0;align-items:flex-start"><span style="min-width:220px">'
                           f'{theme.esc(k)}</span><b style="font-weight:500">{theme.esc(v)}</b></div>' for k, v in rows[key])
            theme.md(body)
    try:
        _build(s)
        ok, problem = True, ""
    except ValueError as exc:
        ok, problem = False, str(exc)
    if not ok:
        st.error(problem)
    _nav(3, ok)


def _step_run(s, settings: Settings) -> None:
    with st.container(key="card_nd_run"):
        theme.md(theme.card_header("Run AI analysis", "spark", f"Engine: {settings.describe()}"))
        theme.md('<ol class="numbered">'
                 '<li>Assemble the entries into a case file with the same structure as the pilot set.</li>'
                 '<li>Extract source-linked facts from the customer message and the records.</li>'
                 '<li>Retrieve the SLA clauses those facts turn on.</li>'
                 '<li>Rule on the case and cross-check the ruling.</li></ol>')
        st.caption("A case entered here has no reference label, so it is not scored. It appears in Case history "
                   "for this session once it has been ruled on.")
        st.button("Run AI analysis", type="primary", icon=":material/play_arrow:", width="stretch", key="nd_run",
                  on_click=_launch)
        if s.get("nd_error"):
            st.error(s.pop("nd_error"))
    _nav_back_only()


def _launch() -> None:
    """Build the case and open it on the AI analysis page, which runs the ruling."""
    try:
        case = _build(st.session_state)
    except ValueError as exc:
        st.session_state["nd_error"] = str(exc)
        return
    case["_source"] = "New dispute"
    analysis_page.open_case(case, auto_run=True)


def _nav_back_only() -> None:
    st.write("")
    back, _ = st.columns([1, 3.6])
    back.button("Back", icon=":material/arrow_back:", on_click=_go, args=(3,), width="stretch", key="nd_back_4")


def render(settings: Settings) -> None:
    s = _state()
    theme.page_header("Create a new case", "Submit a delivery dispute for AI-assisted adjudication. Paste the "
                                           "customer's message and fill in what you would look up in the order "
                                           "and delivery systems; the same pipeline then rules on it.")
    step = int(s["nd_step"])
    theme.stepper(STEPS, current=step)
    [_step_case, _step_arguments, _step_evidence, _step_review][step](s) if step < 4 else _step_run(s, settings)
