"""Case history — every stored case, plus disputes entered this session, with search and filters.

Cases come from the three case files (pilot, counterfactual, held-out). A case's status is the
ruling made on it in this session, if any; reference labels are not shown here.
"""

from datetime import datetime
from typing import Any, Dict, List

import streamlit as st

from frontend.screens import analysis_page as analysis
from frontend.components import theme
from frontend.components.run_settings import Settings
from backend.evaluation.datasets import load_cases

DATASET_NAMES = {"pilot": "Pilot", "counterfactual": "Counterfactual", "heldout": "Held-out"}
STATUSES = ["All statuses", "Not yet ruled", "Approved", "Rejected", "Escalated"]
SORTS = ["Newest filed first", "Oldest filed first", "Recently ruled first", "Case ID"]
PAGE_SIZE = 12


@st.cache_data(show_spinner=False)
def _stored_cases() -> List[Dict[str, Any]]:
    out = []
    for name, label in DATASET_NAMES.items():
        try:
            cases = load_cases(name)
        except (KeyError, OSError):
            continue
        for case in cases:
            out.append({**case, "_dataset": label})
    return out


def _records() -> List[Dict[str, Any]]:
    history = st.session_state.get(analysis.HISTORY_KEY, {})
    records = []
    seen = set()
    for case in _stored_cases() + [h["case"] for h in history.values() if h["case"]["case_id"]
                                   not in {c["case_id"] for c in _stored_cases()}]:
        if case["case_id"] in seen:
            continue
        seen.add(case["case_id"])
        entry = history.get(case["case_id"])
        result = entry["result"] if entry else None
        text = " ".join(str(i.get("text", "")) for i in case.get("customer_evidence", []))
        records.append({
            "case": case, "id": case["case_id"], "title": analysis.case_title(case),
            "category": analysis.kind_of(case), "dataset": case.get("_dataset", "New dispute"),
            "decision": result.decision if result else None, "filed": analysis.filed_at(case),
            "ruled_at": entry["ruled_at"] if entry else None, "search": f"{case['case_id']} "
            f"{case.get('order', {}).get('product_name', '')} {text}".lower(),
        })
    return records


def _open(record: Dict[str, Any]) -> None:
    case = dict(record["case"])
    if record["dataset"] not in ("Pilot",):
        case["_source"] = f"{record['dataset']} case" if record["dataset"] != "New dispute" else "New dispute"
    else:
        case.pop("_source", None)
    analysis.open_case(case)


def render(settings: Settings) -> None:
    theme.page_header("Case history", "Every dispute on file, and the rulings made on them in this session. "
                                      "Open a case to see its full AI analysis.")
    records = _records()
    ruled = sum(1 for r in records if r["decision"])
    theme.md('<div class="metrics" style="grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:18px">'
             + theme.metric_card(str(len(records)), "Cases on file", "file", "pilot, counterfactual, held-out and new")
             + theme.metric_card(str(ruled), "Ruled this session", "gavel", "rulings made since the app was opened",
                                 tint="#DCFCE7", colour=theme.SUCCESS)
             + theme.metric_card(str(sum(1 for r in records if r["category"] == "Damaged goods")), "Damaged goods",
                                 "layers", tint="#F5F3FF", colour="#6D28D9")
             + theme.metric_card(str(sum(1 for r in records if r["category"] == "COD mismatch")), "COD mismatch",
                                 "chart", tint="#FEF3C7", colour=theme.WARNING)
             + "</div>")

    with st.container(key="card_history"):
        f1, f2, f3, f4, f5 = st.columns([2.2, 1.2, 1.2, 1.2, 1.3])
        query = f1.text_input("Search", placeholder="Search case ID, product or message…", key="hist_q",
                              label_visibility="collapsed")
        category = f2.selectbox("Category", ["All categories", "Damaged goods", "COD mismatch"], key="hist_cat",
                                label_visibility="collapsed")
        dataset = f3.selectbox("Dataset", ["All datasets", "Pilot", "Counterfactual", "Held-out", "New dispute"],
                               key="hist_ds", label_visibility="collapsed")
        status = f4.selectbox("Status", STATUSES, key="hist_status", label_visibility="collapsed")
        sort = f5.selectbox("Sort", SORTS, key="hist_sort", label_visibility="collapsed")

        word = {"Approved": "APPROVE", "Rejected": "REJECT", "Escalated": "ESCALATE"}
        shown = [r for r in records
                 if (not query or query.lower().strip() in r["search"])
                 and (category == "All categories" or r["category"] == category)
                 and (dataset == "All datasets" or r["dataset"] == dataset)
                 and (status == "All statuses" or (status == "Not yet ruled" and not r["decision"])
                      or r["decision"] == word.get(status))]
        floor = datetime.min
        if sort == "Newest filed first":
            shown.sort(key=lambda r: (r["filed"] or floor).replace(tzinfo=None), reverse=True)
        elif sort == "Oldest filed first":
            shown.sort(key=lambda r: (r["filed"] or floor).replace(tzinfo=None))
        elif sort == "Recently ruled first":
            shown.sort(key=lambda r: r["ruled_at"] or floor, reverse=True)
        else:
            shown.sort(key=lambda r: r["id"])

        if not shown:
            theme.md(f'<div style="text-align:center;padding:36px 0;color:{theme.MUTED}">'
                     f'{theme.icon("file", 36)}<div style="font-weight:600;color:{theme.TEXT};margin-top:8px">'
                     'No cases match these filters</div><div class="muted">Clear the search or choose '
                     '“All” in a filter.</div></div>')
            return

        pages = max(1, -(-len(shown) // PAGE_SIZE))
        page = int(st.session_state.get("hist_page", 1))
        page = min(max(page, 1), pages)
        rows = shown[(page - 1) * PAGE_SIZE: page * PAGE_SIZE]

        widths = [1.1, 2.6, 1.4, 1.2, 1.3, 1.5, 0.9]
        head = st.columns(widths)
        for col, name in zip(head, ["Case ID", "Dispute", "Category", "Dataset", "Status", "Filed", ""]):
            col.markdown(f'<div class="th">{name}</div>', unsafe_allow_html=True)
        for record in rows:
            theme.md('<div class="row-rule"></div>')
            cols = st.columns(widths, vertical_alignment="center")
            cols[0].markdown(f'<div class="td td-id">{theme.esc(record["id"])}</div>', unsafe_allow_html=True)
            cols[1].markdown(f'<div class="td">{theme.esc(record["title"])}</div>', unsafe_allow_html=True)
            cols[2].markdown(f'<div class="td">{theme.esc(record["category"])}</div>', unsafe_allow_html=True)
            cols[3].markdown(f'<div class="td">{theme.esc(record["dataset"])}</div>', unsafe_allow_html=True)
            cols[4].markdown(theme.decision_badge(record["decision"]), unsafe_allow_html=True)
            filed = record["filed"].strftime("%d %b %Y") if record["filed"] else "—"
            cols[5].markdown(f'<div class="td">{filed}</div>', unsafe_allow_html=True)
            cols[6].button("Open", key=f"hist_open::{record['id']}", on_click=_open, args=(record,), width="stretch")

        st.write("")
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.caption(f"Showing {len(rows)} of {len(shown)} cases (page {page} of {pages}).")
        if pages > 1:
            right.number_input("Page", 1, pages, value=page, key="hist_page", label_visibility="collapsed")
