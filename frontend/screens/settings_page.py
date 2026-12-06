"""Settings — the decision engine, model, prompt, safeguards and retrieval used on every page.

The widgets write to `cfg_*` keys in session state; frontend/main.py builds the run Settings from
those keys on every run, so a change here applies everywhere.
"""

import streamlit as st

from frontend.components import quota_panel, theme
from frontend.components.run_settings import Settings
from backend.clause_matching.clause_retrieval import dense_available
from backend.clause_matching.sla_clauses import load_clauses, sla_version
from backend.evidence_extraction.case_loader import load_cases
from models.llm import all_models, available_models, provider_status
from backend.reasoning_engine.adjudicator import PROMPT_STYLES

ENGINE_LABELS = {
    "auto": "Automatic (LLM if configured)",
    "llm": "LLM reasoning engine",
    "rules": "Rules engine (offline)",
}
STYLE_LABELS = {"zero_shot": "Zero-shot", "facts": "Fact-grounded", "cot": "Fact-grounded + reasoning steps"}


def render(settings: Settings) -> None:
    theme.page_header("Settings", "Choose how disputes are decided. These settings apply to every page "
                                  "for this session.")
    usable = set(available_models())
    has_dense = dense_available()  # cached after the first load in frontend/main.py
    left, right = st.columns([1.25, 1], gap="large")

    with left:
        with st.container(key="card_engine"):
            theme.md(theme.card_header("Decision engine", "gavel", "Which engine rules on a case"))
            engine = st.selectbox("Decision engine", list(ENGINE_LABELS), format_func=ENGINE_LABELS.get,
                                  key="cfg_engine",
                                  help="The rules engine needs no API key and is used as the cross-check for the LLM.")
            st.selectbox("Model", all_models(), key="cfg_model", disabled=engine == "rules",
                         format_func=lambda m: m if m in usable else f"{m} (no key)")
            st.selectbox("Prompt style", list(PROMPT_STYLES), key="cfg_style", format_func=STYLE_LABELS.get,
                         disabled=engine == "rules")

        with st.container(key="card_guard"):
            theme.md(theme.card_header("Safeguards", "shield", "When an LLM ruling goes to a person instead"))
            st.checkbox("Escalate when the rules engine disagrees", key="cfg_guard", disabled=engine == "rules",
                        help="Sends the model's ruling to manual review whenever the deterministic rules engine "
                             "reaches a different decision.")
            st.slider("Escalate below confidence", 0.0, 0.95, step=0.05, key="cfg_min_conf",
                      disabled=engine == "rules",
                      help="0 turns this off. Rulings the model is less sure of than this go to manual review.")

        with st.container(key="card_retrieval"):
            theme.md(theme.card_header("Clause retrieval", "layers", "How SLA clauses are picked for the ruling"))
            methods = ["hybrid", "lexical", "bm25"] + (["dense"] if has_dense else [])
            if st.session_state.get("cfg_retrieval") not in methods:
                st.session_state["cfg_retrieval"] = "hybrid"
            st.selectbox("Clause retriever", methods, key="cfg_retrieval")
            st.slider("Clauses ranked into context", 2, 20, key="cfg_top_k",
                      help="Priority rules, eligibility gates, fact-triggered and cross-referenced clauses are "
                           "always added on top.")

    with right:
        with st.container(key="card_status"):
            theme.md(theme.card_header("System status", "zap", "What is available on this deployment"))
            for row in provider_status():
                if row["enabled"]:
                    theme.status(row["label"], bool(row["available"]), str(row["status"]))
            theme.status("Rules engine", True, "ready")
            theme.status("Embedding retriever", has_dense, "loaded" if has_dense else "not installed")
            theme.status(f"SLA v{sla_version()}", True, f"{len(load_clauses())} clauses")
            theme.status("Pilot dataset", True, f"{len(load_cases())} cases")
            if engine != "rules" and not settings.llm_ready:
                st.caption("No LLM key is configured, so cases are decided by the rules engine. Add GROQ_API_KEY "
                           "to .env (or Streamlit secrets) to use the model.")
        if engine != "rules":
            with st.container(key="card_quota"):
                quota_panel.render(settings.model, settings.llm_ready)
