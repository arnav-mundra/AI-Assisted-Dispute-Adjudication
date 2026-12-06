"""Dispute Adjudicator — application entry point.

    python -m streamlit run frontend/main.py

Pipeline (each stage is its own package and can be replaced independently):

    case evidence ─► evidence extraction  backend/evidence_extraction/   (Phase 2)
                  ─► clause retrieval     backend/clause_matching/       (Phase 3)
                  ─► reasoning engine     backend/reasoning_engine/ + models/llm/  (Phase 4)
                  ─► validation + rules cross-check
                  ─► evaluation           backend/evaluation/            (Phase 6)
"""

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="Dispute Adjudicator", page_icon="⚖️", layout="wide",
                   initial_sidebar_state="expanded")

from frontend.components import theme  # noqa: E402
from frontend.screens import (  # noqa: E402
    analysis_page, case_history_page, new_dispute_page, overview_page, policy_page, reports_page,
    settings_page, whatif_page,
)
from frontend.components.run_settings import Settings  # noqa: E402
from backend.clause_matching.clause_retrieval import dense_available  # noqa: E402
from backend.clause_matching.sla_clauses import load_clauses, sla_version  # noqa: E402
from models.llm import all_models, available_models  # noqa: E402
from backend.reasoning_engine.adjudicator import default_model  # noqa: E402

theme.inject_css()

# Page name -> (module, Material icon shown in the navigation).
PAGES = {
    "Overview": (overview_page, "home"),
    "New dispute": (new_dispute_page, "add_circle"),
    "Case history": (case_history_page, "folder_open"),
    "AI analysis": (analysis_page, "query_stats"),
    "What-if explorer": (whatif_page, "tune"),
    "Reports": (reports_page, "bar_chart"),
    "SLA policy": (policy_page, "menu_book"),
    "Settings": (settings_page, "settings"),
}

# Run settings live in session state rather than in sidebar widgets, so they apply on every page and
# survive while the Settings page (where their widgets are drawn) is not shown.
models = all_models()
preferred = default_model()
DEFAULTS = {"cfg_engine": "auto", "cfg_model": preferred if preferred in models else models[0],
            "cfg_style": "facts", "cfg_guard": False, "cfg_min_conf": 0.0, "cfg_retrieval": "hybrid",
            "cfg_top_k": 8}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)
    st.session_state[key] = st.session_state[key]  # keeps widget-bound values when the widget is not drawn
if st.session_state["cfg_model"] not in models:
    st.session_state["cfg_model"] = DEFAULTS["cfg_model"]
st.session_state.setdefault("page", "Overview")

usable = set(available_models())
settings = Settings(engine=st.session_state["cfg_engine"], model=st.session_state["cfg_model"],
                    prompt_style=st.session_state["cfg_style"], retrieval=st.session_state["cfg_retrieval"],
                    top_k=int(st.session_state["cfg_top_k"]), llm_ready=st.session_state["cfg_model"] in usable,
                    guard=bool(st.session_state["cfg_guard"]), min_confidence=float(st.session_state["cfg_min_conf"]))

with st.sidebar:
    theme.brand()
    page = st.radio("Go to", list(PAGES), key="page", label_visibility="collapsed",
                    format_func=lambda name: f":material/{PAGES[name][1]}: {name}")
    st.divider()
    with st.spinner("Loading the embedding model (first launch only, ~30 s)…"):
        dense_available()  # loads once per process; Settings and retrieval reuse it
    if settings.effective_engine == "llm":
        theme.side_status(f"AI analysis online · {settings.model.split('/')[-1]}", True)
    else:
        theme.side_status("Rules engine · offline mode", False)
    theme.side_card("AI Adjudication", f"Rulings on delivery disputes, grounded in SLA v{sla_version()} "
                                       f"({len(load_clauses())} clauses) and checked by a rules engine.")

chip = (f"{settings.model.split('/')[-1]} · {settings.prompt_style.replace('_', '-')} prompt"
        if settings.effective_engine == "llm" else "Rules engine (offline)")
theme.topbar([page], chip, settings.effective_engine == "llm")
PAGES[page][0].render(settings)
