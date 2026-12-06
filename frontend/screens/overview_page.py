"""Overview — the workspace dashboard: what is on file, how well the system does, where to start.

Every number is read from the case files, the frozen label files or the saved evaluation runs.
"""

from datetime import datetime, timedelta, timezone

import streamlit as st

from frontend.screens import analysis_page as analysis
from frontend.components import theme
from frontend.components.run_settings import Settings
from backend.clause_matching.clause_retrieval import governing_recall
from backend.evaluation.datasets import available_datasets, load_dataset
from backend.evaluation.experiment import list_runs
from backend.evidence_extraction.case_loader import get_case, load_cases

IST = timezone(timedelta(hours=5, minutes=30))
SHOWCASE = ("DG-005", "COD-003", "DG-004")  # the three cases the demo opens first

PIPELINE = [
    ("Evidence", "Chat and email from the customer, the agent's statement, the delivery photo, route and cash logs."),
    ("Facts", "The extractor reads the timing, what the photo shows, the amounts and the evidence on file — "
              "each fact linked to its source."),
    ("Clauses", "A hybrid retriever picks the SLA clauses the case turns on, including those its facts trigger."),
    ("Ruling", "An LLM decides approve, reject or escalate, citing clauses and evidence. A rules engine "
               "checks it, or decides alone when offline."),
    ("Evaluation", "Every configuration is scored against reference rulings and simple baselines."),
]

HERO_ART = f"""<svg class="hero-art" width="250" height="210" viewBox="0 0 250 210" aria-hidden="true">
  <circle cx="170" cy="120" r="110" fill="#DCE7FF" opacity=".55"/>
  <rect x="40" y="168" width="150" height="20" rx="5" fill="#1E3A8A"/>
  <rect x="52" y="150" width="130" height="18" rx="5" fill="#2563EB"/>
  <rect x="58" y="154" width="118" height="10" rx="3" fill="#E6EEFF"/>
  <g stroke="#172554" stroke-width="5" stroke-linecap="round" fill="none">
    <path d="M150 30v118"/><path d="M98 52h104"/><path d="M128 148h44"/>
  </g>
  <circle cx="150" cy="28" r="7" fill="#172554"/>
  <path d="M98 52l-20 46h40z" fill="none" stroke="#172554" stroke-width="3"/>
  <path d="M74 98a24 10 0 0 0 48 0z" fill="#2563EB"/>
  <path d="M202 52l-20 46h40z" fill="none" stroke="#172554" stroke-width="3"/>
  <path d="M178 98a24 10 0 0 0 48 0z" fill="#2563EB"/>
  <g transform="rotate(8 215 160)"><rect x="190" y="118" width="54" height="68" rx="5" fill="#FFFFFF" stroke="#BFD3FE" stroke-width="2"/>
  <path d="M200 134h34M200 146h34M200 158h24" stroke="#93B4FB" stroke-width="3" stroke-linecap="round"/></g>
</svg>"""


def _greeting() -> str:
    hour = datetime.now(IST).hour
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"


@st.cache_data(show_spinner=False)
def _reference_mix():
    """Reference decisions across every labelled dataset (for the Quick insights chart)."""
    counts = {"APPROVE": 0, "REJECT": 0, "ESCALATE": 0}
    sizes = {}
    for name in available_datasets():
        cases, labels = load_dataset(name)
        sizes[name] = len(cases)
        for label in labels:
            if label.get("decision") in counts:
                counts[label["decision"]] += 1
    return counts, sizes


def _new_case() -> None:
    st.session_state["page"] = "New dispute"


def _all_cases() -> None:
    st.session_state["page"] = "Case history"


def _open(case_id: str) -> None:
    analysis.open_case(get_case(case_id))


def render(settings: Settings) -> None:
    counts, sizes = _reference_mix()
    heldout = list_runs("heldout")
    llm_heldout = [r for r in heldout if r["config"]["engine"] == "llm"]
    rules_heldout = next((r for r in heldout if r["config"]["engine"] == "rules"), None)
    best = max(llm_heldout, key=lambda r: r["metrics"]["decision_accuracy"]) if llm_heldout else None
    history = st.session_state.get(analysis.HISTORY_KEY, {})

    left, right = st.columns([1.05, 1], gap="medium")
    with left:
        theme.md(f'<div class="eyebrow">Overview</div><div class="hello">{_greeting()}</div>'
                 '<div class="hello-sub">Your dispute resolution workspace</div>')
        total = sum(sizes.values())
        accuracy = (theme.metric_card(f"{best['metrics']['decision_accuracy']:.0%}", "Held-out accuracy", "gavel",
                                      f"best LLM on {best['metrics']['n']} blind cases",
                                      delta=f"baseline {rules_heldout['baselines']['majority_class']['decision_accuracy']:.0%}"
                                      if rules_heldout else "", tint="#F3E8FF", colour="#7C3AED")
                    if best else theme.metric_card("—", "Held-out accuracy", "gavel", "no held-out run saved"))
        theme.md('<div class="metrics">'
                 + theme.metric_card(str(total), "Total cases", "file",
                                     " · ".join(f"{n} {k.replace('heldout', 'held-out')}" for k, n in sizes.items()))
                 + accuracy + "</div>")
    with right:
        with st.container(key="card_hero"):
            theme.md(HERO_ART + '<div class="hero-t">Start a new adjudication</div>'
                     '<div class="hero-s">Submit a delivery dispute for structured, SLA-grounded AI analysis.</div>')
            st.button("Create new case", type="primary", icon=":material/add:", on_click=_new_case,
                      key="ov_new_case")

    st.write("")
    left, right = st.columns([1.6, 1], gap="medium")
    with left:
        with st.container(key="card_cases"):
            head, link = st.columns([3, 1.2], vertical_alignment="center")
            head.markdown(theme.card_header("Pilot cases", "file", "The ten disputes the demo is built around"),
                          unsafe_allow_html=True)
            link.button("View all cases", icon=":material/arrow_forward:", on_click=_all_cases, key="ov_all",
                        width="stretch")
            cases = load_cases()
            order = sorted(cases, key=lambda c: (c["case_id"] not in SHOWCASE, c["case_id"]))
            widths = [0.95, 2.3, 1.35, 1.3, 1.15, 1.05]
            cols = st.columns(widths)
            for col, name in zip(cols, ["Case ID", "Dispute", "Category", "Status", "Filed", ""]):
                col.markdown(f'<div class="th">{name}</div>', unsafe_allow_html=True)
            for case in order[:7]:
                theme.md('<div class="row-rule"></div>')
                entry = history.get(case["case_id"])
                cols = st.columns(widths, vertical_alignment="center")
                star = ' <span class="tag">demo pick</span>' if case["case_id"] in SHOWCASE else ""
                cols[0].markdown(f'<div class="td td-id">{case["case_id"]}</div>', unsafe_allow_html=True)
                cols[1].markdown(f'<div class="td">{theme.esc(analysis.case_title(case))}{star}</div>',
                                 unsafe_allow_html=True)
                cols[2].markdown(f'<div class="td">{analysis.kind_of(case)}</div>', unsafe_allow_html=True)
                cols[3].markdown(theme.decision_badge(entry["result"].decision if entry else None),
                                 unsafe_allow_html=True)
                filed = analysis.filed_at(case)
                cols[4].markdown(f'<div class="td">{filed.strftime("%d %b %Y") if filed else "—"}</div>',
                                 unsafe_allow_html=True)
                cols[5].button("Open", key=f"ov_open::{case['case_id']}", on_click=_open, args=(case["case_id"],),
                               width="stretch")
    with right:
        total = sum(counts.values())
        theme.card("Quick insights", "chart", theme.donut(
            [("Approve", counts["APPROVE"], theme.SUCCESS), ("Reject", counts["REJECT"], "#3B82F6"),
             ("Escalate", counts["ESCALATE"], "#F59E0B")], str(total), "Cases"),
            sub="Reference rulings across every labelled case")
        if settings.effective_engine == "llm":
            theme.card("AI analysis ready", "zap", f'<div class="muted">{theme.esc(settings.model)} rules on new '
                       'disputes, citing SLA clauses and evidence; the rules engine cross-checks every ruling.</div>',
                       right=theme.badge("Online", "ok"))
        else:
            theme.card("Rules engine ready", "zap", '<div class="muted">No LLM key is configured, so the '
                       'deterministic rules engine decides every case. Add <code>GROQ_API_KEY</code> to switch '
                       'the model on.</div>', right=theme.badge("Offline mode", "warn"))

    theme.subhead("Results on unseen cases")
    tiles = []
    if best:
        tiles.append(theme.metric_card(f"{best['metrics']['decision_accuracy']:.0%}", "Best LLM, held-out",
                                       "spark", best["label"]))
    if rules_heldout:
        tiles.append(theme.metric_card(f"{rules_heldout['metrics']['decision_accuracy']:.0%}",
                                       "Rules engine, held-out", "scale", "same 34 blind cases"))
        tiles.append(theme.metric_card(f"{rules_heldout['baselines']['majority_class']['decision_accuracy']:.0%}",
                                       "Majority-class baseline", "chart", "held-out set, for scale",
                                       tint="#F1F5F9", colour=theme.MUTED))
    stress = next((r for r in list_runs("counterfactual") if r["config"]["engine"] == "rules"), None)
    if stress:
        m = stress["metrics"]
        tiles.append(theme.metric_card(f"{sum(1 for r in m['per_case'] if r['correct'])}/{m['n']}",
                                       "Counterfactual stress cases", "shield", "ruled correctly by the rules engine",
                                       tint="#DCFCE7", colour=theme.SUCCESS))
    theme.md(f'<div class="metrics" style="grid-template-columns:repeat({max(1, len(tiles))},minmax(0,1fr))">'
             + "".join(tiles) + "</div>")
    pilot_llm = [r for r in list_runs("pilot") if r["config"]["engine"] == "llm"]
    if pilot_llm:
        st.caption(f"Pilot set (10 cases, in-sample — the rules were written with these visible): best LLM "
                   f"{max(r['metrics']['decision_accuracy'] for r in pilot_llm):.0%}; governing clauses retrieved "
                   f"at k=4: {governing_recall('hybrid', 4)['recall']:.0%}.")

    theme.subhead("How a dispute is decided")
    theme.md('<div class="pipe">' + "".join(
        f"<div><b>{i}</b><strong>{name}</strong><span>{theme.esc(text)}</span></div>"
        for i, (name, text) in enumerate(PIPELINE, 1)) + "</div>")
