"""Visual system and presentation components.

Direction: a LegalTech SaaS workspace. A navy shell, white cards on a cool grey
page, one accent blue for actions and clause citations, and three ruling colours.
Every number and label shown is read from the pipeline; nothing is decorative data.
"""

from __future__ import annotations

import html
from datetime import datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import streamlit as st

# Palette (LegalTech SaaS): navy shell, white cards on a cool grey page, one accent blue.
NAVY = "#172554"
NAVY_2 = "#1E3A8A"
ACCENT = "#2563EB"
BG = "#F5F7FB"
TEXT = "#172033"
MUTED = "#64748B"
BORDER = "#E2E8F0"
SUCCESS = "#16A34A"
WARNING = "#D97706"
DANGER = "#DC2626"

# Older names kept so every page keeps working.
INK = TEXT
INK_SOFT = MUTED
INK_FAINT = "#94A3B8"
PAPER = BG
RULE = BORDER
CITE = ACCENT

RULING = {
    "APPROVE": {"ink": SUCCESS, "wash": "#DCFCE7", "word": "Approved", "verb": "Approve",
                "sub": "Claim upheld under the SLA"},
    "REJECT": {"ink": DANGER, "wash": "#FEE2E2", "word": "Rejected", "verb": "Reject",
               "sub": "Claim not upheld under the SLA"},
    "ESCALATE": {"ink": WARNING, "wash": "#FEF3C7", "word": "Escalated", "verb": "Escalate",
                 "sub": "Sent to a human reviewer"},
}

RESOLUTION_WORDS = {
    "REPLACEMENT_DEFAULT": "Free replacement",
    "REFUND": "Refund",
    "PARTIAL_REFUND": "Partial refund",
    "NO_CUSTOMER_ACTION": "No customer action",
    "NO_STANDARD_RESOLUTION": "No standard resolution",
    "MANUAL_REVIEW": "Manual review",
}

SECTION_NAMES = {
    "customer_evidence": "Customer",
    "agent_evidence": "Delivery agent",
    "delivery_evidence": "Delivery records",
}

# Lucide-style outline icons (24×24, stroke = currentColor).
ICONS = {
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>'
            '<path d="M16 13H8"/><path d="M16 17H8"/><path d="M10 9H8"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "scale": '<path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>'
             '<path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/>'
             '<path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    "alert": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/>'
             '<path d="M12 9v4"/><path d="M12 17h.01"/>',
    "x": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/>',
    "truck": '<path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/>'
             '<path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.62l-3.48-4.35A1 1 0 0 0 17.52 8H14"/>'
             '<circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/>',
    "layers": '<path d="m12 2 10 5-10 5L2 7z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/>',
    "spark": '<path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2z"/>',
    "info": '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "list": '<path d="M8 6h13"/><path d="M8 12h13"/><path d="M8 18h13"/><path d="M3 6h.01"/>'
            '<path d="M3 12h.01"/><path d="M3 18h.01"/>',
    "book": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    "gavel": '<path d="m14 13-7.5 7.5a2.12 2.12 0 0 1-3-3L11 10"/><path d="m16 16 6-6"/><path d="m8 8 6-6"/>'
             '<path d="m9 7 8 8"/><path d="m21 11-8-8"/>',
    "home": '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
}


def icon(name: str, size: int = 20, colour: str = "currentColor") -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{colour}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
            f'{ICONS.get(name, "")}</svg>')


CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"], .stMarkdown, .stText, button, input, textarea, select, label {{
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
}}
.stApp {{ background: {BG}; color: {TEXT}; }}
.block-container {{ padding-top: 1.2rem; padding-bottom: 4rem; max-width: 1400px; }}
#MainMenu, footer {{ visibility: hidden; }}
header[data-testid="stHeader"] {{ background: transparent; }}
h1, h2, h3 {{ color: {TEXT}; letter-spacing: -0.02em; }}
[data-testid="stMain"] p, [data-testid="stMain"] li {{ color: {TEXT}; }}

/* ---------------- Sidebar shell */
section[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, {NAVY} 0%, {NAVY} 72%, #1B2F6E 100%); min-width: 272px; }}
section[data-testid="stSidebar"] * {{ color: #E2E8F0; }}
section[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,.12); margin: 14px 0; }}
.brand {{ display:flex; gap:12px; align-items:center; padding: 6px 4px 22px 4px; }}
.brand svg {{ flex: none; }}
.brand-name {{ font-size: 1.28rem; font-weight: 800; color: #FFFFFF; letter-spacing: .01em; line-height:1.1; }}
.brand-sub {{ font-size: .76rem; color: #BFCBE3 !important; margin-top: 3px; }}

/* Navigation: the page radio, restyled as a nav list */
section[data-testid="stSidebar"] [data-testid="stRadio"] > label {{ display:none; }}
section[data-testid="stSidebar"] [role="radiogroup"] {{ gap: 4px; }}
section[data-testid="stSidebar"] [role="radiogroup"] > label {{
  width: 100%; margin: 0; padding: 10px 14px; border-radius: 10px; cursor: pointer;
  transition: background .15s ease; }}
section[data-testid="stSidebar"] [role="radiogroup"] > label:hover {{ background: rgba(255,255,255,.07); }}
section[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child:not(:has([data-testid="stMarkdownContainer"])),
section[data-testid="stSidebar"] [data-testid="stRadioOption"] div:has(+ [data-testid="stMarkdownContainer"]) {{ display:none; }}
section[data-testid="stSidebar"] [role="radiogroup"] > label p {{
  font-size: .95rem; font-weight: 500; color: #DCE4F5 !important; display:flex; align-items:center; gap:10px; }}
section[data-testid="stSidebar"] [role="radiogroup"] > label:is([data-selected="true"], :has(input:checked)) {{
  background: linear-gradient(90deg, {ACCENT} 0%, #3B6FF0 100%); box-shadow: 0 6px 16px rgba(37,99,235,.35); }}
section[data-testid="stSidebar"] [role="radiogroup"] > label:is([data-selected="true"], :has(input:checked)) p {{ color:#FFFFFF !important; font-weight:600; }}

.side-pill {{ display:inline-flex; align-items:center; gap:9px; padding: 8px 14px; border-radius: 999px;
  border: 1px solid rgba(74,222,128,.45); background: rgba(22,163,74,.12); font-size:.86rem; font-weight:500; }}
.side-pill i {{ width:9px; height:9px; border-radius:50%; background:#4ADE80; display:inline-block;
  box-shadow: 0 0 0 3px rgba(74,222,128,.18); }}
.side-pill.off {{ border-color: rgba(251,191,36,.45); background: rgba(217,119,6,.12); }}
.side-pill.off i {{ background:#FBBF24; box-shadow: 0 0 0 3px rgba(251,191,36,.18); }}
.side-card {{ margin-top: 16px; padding: 16px; border-radius: 14px; border: 1px solid rgba(255,255,255,.14);
  background: rgba(255,255,255,.05); }}
.side-card b {{ display:block; font-size:.98rem; color:#FFFFFF; margin: 8px 0 4px 0; }}
.side-card span {{ font-size:.8rem; color:#BFCBE3 !important; line-height:1.5; }}
.side-note {{ font-size: .78rem; color: #BFCBE3; line-height: 1.45; margin-top: 8px; }}

/* Settings page status + quota (rendered in the main area) */
.status {{ display:flex; align-items:center; gap:10px; font-size:.9rem; padding:9px 0; border-bottom:1px solid {BORDER}; }}
.status:last-child {{ border-bottom:none; }}
.status i {{ width:9px; height:9px; border-radius:50%; display:inline-block; }}
.quota-head {{ display:flex; justify-content:space-between; align-items:baseline; margin:2px 0 10px 0; }}
.quota-head b {{ font-size:.95rem; font-weight:600; color:{TEXT}; }}
.quota-head span {{ font-size:.8rem; color:{MUTED} !important; }}
.quota-row {{ margin: 0 0 12px 0; }}
.quota-top {{ display:flex; align-items:baseline; gap:8px; font-size:.86rem; color:{TEXT}; }}
.quota-top .q-label {{ font-weight:500; }}
.quota-top .q-reset {{ margin-left:auto; color:{MUTED} !important; font-size:.8rem; }}
.quota-top .q-pct {{ min-width:2.6em; text-align:right; font-variant-numeric:tabular-nums; }}
.quota-bar {{ height:7px; border-radius:4px; background:#E8EDF5; margin-top:6px; overflow:hidden; }}
.quota-bar i {{ display:block; height:100%; border-radius:4px; }}
.quota-sub {{ font-size:.76rem; color:{MUTED} !important; margin-top:4px; }}
.quota-blocked {{ font-size:.82rem; color:#991B1B !important; background:#FEE2E2; border-radius:8px;
  padding:8px 10px; margin:0 0 10px 0; line-height:1.4; }}

/* ---------------- Top bar */
.topbar {{ display:flex; align-items:center; gap:10px; padding: 4px 0 14px 0; margin-bottom: 18px;
  border-bottom: 1px solid {BORDER}; font-size:.9rem; color:{MUTED}; }}
.topbar .crumb {{ display:flex; align-items:center; gap:8px; }}
.topbar .crumb b {{ color:{TEXT}; font-weight:600; }}
.topbar .sep {{ color:#CBD5E1; }}
.topbar .chip {{ margin-left:auto; display:inline-flex; align-items:center; gap:8px; padding:6px 12px;
  border-radius:999px; background:#FFFFFF; border:1px solid {BORDER}; font-size:.82rem; color:{TEXT}; }}
.topbar .chip i {{ width:8px; height:8px; border-radius:50%; display:inline-block; }}

/* ---------------- Headings */
.eyebrow {{ font-size:.8rem; font-weight:600; letter-spacing:.16em; color:{MUTED}; text-transform:uppercase; margin-bottom:6px; }}
.hello {{ font-size: 2.6rem; font-weight: 800; color:{TEXT}; letter-spacing:-.03em; line-height:1.05; }}
.hello-sub {{ font-size: 1.15rem; color:{MUTED}; margin: 6px 0 22px 0; }}
.page-title {{ font-size: 2.1rem; font-weight: 800; color: {TEXT}; letter-spacing: -0.03em;
  line-height: 1.15; margin: 0 0 .3rem 0; }}
.page-lede {{ color: {MUTED}; font-size: 1rem; line-height: 1.55; max-width: 78ch; margin-bottom: 1.2rem; }}
.subhead {{ font-size: 1.08rem; font-weight: 700; color: {TEXT}; margin: 1.6rem 0 .6rem 0; }}
.muted {{ color: {MUTED}; font-size: .86rem; }}

/* ---------------- Cards */
.card, div[class*="st-key-card"] {{ background:#FFFFFF; border:1px solid {BORDER}; border-radius:16px;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04); }}
.card {{ padding: 18px 20px; margin-bottom: 16px; }}
div[class*="st-key-card"] {{ padding: 18px 20px 14px 20px; }}
.card-h {{ display:flex; align-items:center; gap:12px; margin-bottom: 12px; }}
.card-h .ico {{ width:38px; height:38px; border-radius:10px; background:#EEF3FF; color:{ACCENT};
  display:flex; align-items:center; justify-content:center; flex:none; }}
.card-h .t {{ font-size:1.12rem; font-weight:700; color:{TEXT}; letter-spacing:-.01em; }}
.card-h .s {{ font-size:.82rem; color:{MUTED}; }}
.card-h .r {{ margin-left:auto; }}
.tag {{ display:inline-block; font-size:.76rem; font-weight:600; padding:3px 10px; border-radius:999px;
  background:#EEF3FF; color:{ACCENT}; border:1px solid #D6E2FF; white-space:nowrap; }}
.badge {{ display:inline-flex; align-items:center; gap:6px; font-size:.8rem; font-weight:600; padding:4px 11px;
  border-radius:999px; white-space:nowrap; }}
.badge i {{ width:7px; height:7px; border-radius:50%; display:inline-block; background: currentColor; }}
.b-ok {{ background:#DCFCE7; color:#15803D; }} .b-bad {{ background:#FEE2E2; color:#B91C1C; }}
.b-warn {{ background:#FEF3C7; color:#B45309; }} .b-info {{ background:#DBEAFE; color:#1D4ED8; }}
.b-none {{ background:#F1F5F9; color:{MUTED}; }}

[data-testid="stMain"] textarea, [data-testid="stMain"] input {{ font-family:'Inter', system-ui, sans-serif !important;
  font-size:.92rem !important; color:{TEXT} !important; }}
div.st-key-card_nd_claimant {{ background: linear-gradient(180deg, #F5F8FF 0%, #FFFFFF 100%); border-color:#D6E2FF; }}
div.st-key-card_nd_respondent {{ background: linear-gradient(180deg, #F7F5FF 0%, #FFFFFF 100%); border-color:#E4DEFF; }}
div.st-key-card_nd_respondent .card-h .ico {{ background:#EDE9FE; color:#6D28D9; }}

/* Metric cards */
.metrics {{ display:grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap:16px; }}
.metric {{ background:#FFFFFF; border:1px solid {BORDER}; border-radius:16px; padding:18px 20px;
  box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.04); }}
.metric .top {{ display:flex; justify-content:space-between; align-items:flex-start; }}
.metric .ico {{ width:44px; height:44px; border-radius:50%; display:flex; align-items:center; justify-content:center; }}
.metric .delta {{ font-size:.78rem; font-weight:600; padding:4px 10px; border-radius:999px; background:#DCFCE7; color:#15803D; }}
.metric .v {{ font-size:2.5rem; font-weight:800; letter-spacing:-.03em; color:{TEXT}; margin-top:12px; line-height:1;
  font-variant-numeric: tabular-nums; }}
.metric .l {{ font-size:1rem; color:{MUTED}; margin-top:6px; }}
.metric .n {{ font-size:.78rem; color:#94A3B8; margin-top:4px; }}

/* Hero (start a new adjudication) */
div.st-key-card_hero {{ background: linear-gradient(135deg, #F3F7FF 0%, #E6EEFF 100%); border-color:#D6E2FF;
  position:relative; overflow:hidden; min-height: 250px; padding: 26px 28px; }}
.hero-t {{ font-size:1.65rem; font-weight:800; color:{TEXT}; letter-spacing:-.02em; position:relative; z-index:1; }}
.hero-s {{ font-size:1.02rem; color:#334155; margin:8px 0 16px 0; max-width: 30ch; line-height:1.5; position:relative; z-index:1; }}
.hero-art {{ position:absolute; right:-6px; bottom:-10px; opacity:.95; pointer-events:none; }}
div.st-key-card_hero [data-testid="stButton"] {{ position:relative; z-index:1; max-width: 240px; }}

/* Tables built from columns */
.th {{ font-size:.8rem; font-weight:600; color:{MUTED}; padding: 4px 0; }}
.td {{ font-size:.92rem; color:{TEXT}; padding: 6px 0; line-height:1.35; }}
.td-id {{ font-weight:600; color:{ACCENT}; }}
.td small {{ display:block; color:{MUTED}; font-size:.78rem; }}
div[class*="st-key-ov_open"] button, div[class*="st-key-hist_open"] button {{
  min-height: 34px; padding: 0 10px; font-size: .86rem; }}
.row-rule {{ border-top:1px solid #EEF2F7; margin: 2px 0; }}

/* Donut */
.donut-wrap {{ display:flex; align-items:center; gap:24px; }}
.donut {{ width:150px; height:150px; border-radius:50%; flex:none; display:flex; align-items:center; justify-content:center; }}
.donut-hole {{ width:104px; height:104px; border-radius:50%; background:#FFFFFF; display:flex; flex-direction:column;
  align-items:center; justify-content:center; }}
.donut-hole b {{ font-size:1.6rem; font-weight:800; color:{TEXT}; line-height:1; }}
.donut-hole span {{ font-size:.82rem; color:{MUTED}; margin-top:2px; }}
.legend {{ flex:1; }}
.legend div {{ display:flex; align-items:center; gap:10px; padding:9px 0; border-bottom:1px solid #EEF2F7; font-size:.92rem; }}
.legend div:last-child {{ border-bottom:none; }}
.legend i {{ width:11px; height:11px; border-radius:50%; display:inline-block; }}
.legend em {{ font-style:normal; margin-left:auto; color:{MUTED}; font-variant-numeric:tabular-nums; }}

/* Stepper */
.stepper {{ display:flex; align-items:flex-start; margin: 6px 0 22px 0; }}
.step {{ flex:1; display:flex; flex-direction:column; align-items:center; text-align:center; position:relative; }}
.step:not(:last-child):after {{ content:""; position:absolute; top:16px; left:calc(50% + 22px); right:calc(-50% + 22px);
  height:2px; background:{BORDER}; }}
.step.done:not(:last-child):after {{ background:{ACCENT}; }}
.step .dot {{ width:34px; height:34px; border-radius:50%; display:flex; align-items:center; justify-content:center;
  font-size:.92rem; font-weight:700; background:#F1F5F9; color:{MUTED}; border:2px solid {BORDER}; position:relative; z-index:1; }}
.step.done .dot {{ background:{SUCCESS}; border-color:{SUCCESS}; color:#FFFFFF; }}
.step.active .dot {{ background:{ACCENT}; border-color:#BFD3FE; color:#FFFFFF; box-shadow:0 0 0 4px #DBE7FF; }}
.step .sl {{ font-size:.95rem; font-weight:600; color:{TEXT}; margin-top:8px; }}
.step.active .sl {{ color:{ACCENT}; }}
.step.todo .sl {{ color:{MUTED}; font-weight:500; }}
.step .ss {{ font-size:.8rem; color:{MUTED}; margin-top:2px; }}

/* Analysis page blocks */
.kv-row {{ display:flex; flex-wrap:wrap; gap: 10px 26px; margin-top:12px; padding-top:12px; border-top:1px solid #EEF2F7; }}
.kv {{ display:flex; align-items:center; gap:8px; font-size:.9rem; color:{MUTED}; }}
.kv b {{ color:{TEXT}; font-weight:600; }}
.desc {{ font-size:.95rem; line-height:1.55; color:#334155; }}
.party {{ border-radius:14px; border:1px solid {BORDER}; overflow:hidden; background:#FFFFFF; height:100%; }}
.party-h {{ display:flex; align-items:center; gap:10px; padding:12px 16px; background:#F3F7FF; }}
.party.partner .party-h {{ background:#F5F3FF; }}
.party-h b {{ font-size:1.02rem; color:{TEXT}; }}
.party-h .tag {{ margin-left:auto; }}
.party.partner .party-h .tag {{ background:#EDE9FE; color:#6D28D9; border-color:#DDD6FE; }}
.party ul {{ margin:0; padding: 12px 16px 14px 34px; }}
.party li {{ font-size:.88rem; line-height:1.5; margin-bottom:6px; color:#334155; }}
.party li code {{ font-size:.74rem; background:#F1F5F9; color:{MUTED}; padding:1px 5px; border-radius:4px; }}
.ev-group {{ border-radius:12px; padding:12px 14px 10px 14px; margin-bottom:10px; display:flex; gap:12px; }}
.ev-group.g-ok {{ background:#F0FDF4; border:1px solid #DCFCE7; color:{SUCCESS}; }}
.ev-group.g-warn {{ background:#FFFBEB; border:1px solid #FEF3C7; color:{WARNING}; }}
.ev-group.g-bad {{ background:#FEF2F2; border:1px solid #FEE2E2; color:{DANGER}; }}
.ev-group b {{ display:block; font-size:.98rem; color:{TEXT}; margin-bottom:4px; }}
.ev-group ul {{ margin:0; padding-left:18px; }}
.ev-group li {{ font-size:.86rem; color:#334155; line-height:1.45; margin-bottom:3px; }}
.ev-group li span {{ color:{MUTED}; font-size:.76rem; }}
.rules li {{ font-size:.9rem; line-height:1.5; margin-bottom:8px; color:#334155; }}
.rules li b {{ color:{TEXT}; }}
.rec-head {{ font-size:1.42rem; font-weight:700; color:{NAVY_2}; line-height:1.3; letter-spacing:-.01em;
  border-left:4px solid {ACCENT}; padding: 4px 0 4px 14px; margin: 4px 0 14px 0; }}
div.st-key-card_rec {{ background: linear-gradient(135deg, #F5F8FF 0%, #EAF0FF 100%); border-color:#D6E2FF; }}
.numbered {{ counter-reset: n; list-style:none; margin:0; padding:0; }}
.numbered li {{ position:relative; padding: 6px 0 10px 40px; font-size:.92rem; line-height:1.5; color:#334155; }}
.numbered li:before {{ counter-increment:n; content: counter(n); position:absolute; left:0; top:4px; width:26px; height:26px;
  border-radius:50%; background:{ACCENT}; color:#FFFFFF; font-size:.8rem; font-weight:700;
  display:flex; align-items:center; justify-content:center; }}
.numbered li small {{ display:block; color:{MUTED}; font-size:.82rem; }}
.numbered li .tc {{ color:{ACCENT}; font-weight:600; }}
.bullets {{ margin:0; padding-left:18px; }}
.bullets li {{ font-size:.9rem; line-height:1.5; margin-bottom:7px; color:#334155; }}

/* ---------------- Existing components, restyled */
.stage {{ display:flex; align-items:baseline; gap:12px; margin: 1.8rem 0 .7rem 0;
  padding-bottom: .45rem; border-bottom: 1px solid {RULE}; }}
.stage-n {{ font-size: .9rem; font-weight: 700; color: {CITE}; min-width: 1.2rem; }}
.stage-t {{ font-size: 1.12rem; font-weight: 600; color: {INK}; }}
.stage-note {{ color: {INK_FAINT}; font-size: .85rem; margin-left: auto; text-align:right; }}

.case-head {{ display:flex; flex-wrap:wrap; gap: 28px; align-items:flex-end;
  padding: 0 0 14px 0; border-bottom: 2px solid {INK}; margin-bottom: 14px; }}
.case-id {{ font-size: 2.1rem; font-weight: 700; letter-spacing: -0.02em; color: {INK}; line-height:1; }}
.case-kv {{ display:flex; flex-direction:column; gap:2px; }}
.case-k {{ font-size: .76rem; color: {INK_FAINT}; }}
.case-v {{ font-size: .98rem; font-weight: 600; color: {INK}; font-variant-numeric: tabular-nums; }}

.tl {{ position: relative; height: 112px; margin: 6px 6px 4px 6px; }}
.tl-axis {{ position:absolute; left:0; right:0; top:52px; height:2px; background:{RULE}; }}
.tl-window {{ position:absolute; top:46px; height:14px; border-radius:4px;
  background: repeating-linear-gradient(135deg, #DBE7FF 0 6px, #EEF3FF 6px 12px); border: 1px solid #BFD3FE; }}
.tl-mark {{ position:absolute; top:38px; transform: translateX(-50%); text-align:center; width: 150px; }}
.tl-mark.up {{ top:0; display:flex; flex-direction:column-reverse; }}
.tl-mark.up .tl-dot {{ margin: 6px auto 0 auto; }}
.tl-dot {{ width:12px; height:12px; border-radius:50%; margin: 8px auto 6px auto; border: 2px solid #FFFFFF; }}
.tl-lab {{ font-size:.78rem; font-weight:600; color:{INK}; line-height:1.2; }}
.tl-sub {{ font-size:.72rem; color:{INK_FAINT}; font-variant-numeric: tabular-nums; }}
.tl-top {{ position:absolute; top:0; transform: translateX(-50%); font-size:.74rem; color:{INK_SOFT}; white-space:nowrap; }}
.tl-caption {{ font-size: .88rem; color: {INK_SOFT}; margin: 2px 0 6px 0; }}

.ev {{ background:#FFFFFF; border:1px solid {RULE}; border-radius:12px; padding: 12px 15px; margin-bottom: 8px; }}
.ev.cited {{ border-color: {CITE}; box-shadow: inset 3px 0 0 {CITE}; }}
.ev-head {{ display:flex; gap:10px; align-items:baseline; margin-bottom:4px; flex-wrap: wrap; }}
.ev-id {{ font-weight:700; font-size:.84rem; color:{INK}; }}
.ev-type {{ font-size:.76rem; color:{INK_FAINT}; }}
.ev-when {{ font-size:.76rem; color:{INK_FAINT}; margin-left:auto; font-variant-numeric: tabular-nums; }}
.ev-cited {{ font-size:.72rem; font-weight:600; color:{CITE}; }}
.ev-body {{ font-size:.9rem; line-height:1.55; color:{INK}; }}
.ev-img {{ font-size:.84rem; color:{INK_SOFT}; margin-top:6px; padding-left:10px; border-left:2px solid {RULE}; }}
.ev-meta {{ font-size:.78rem; color:{INK_SOFT}; margin-top:6px; }}
.ev-flag {{ font-size:.8rem; color:#92400E; background:#FFFBEB; padding:6px 10px; border-radius:8px; margin-top:8px; }}

table.facts {{ width:100%; border-collapse: separate; border-spacing:0; font-size:.88rem; background:#FFFFFF;
  border:1px solid {RULE}; border-radius:12px; overflow:hidden; }}
table.facts td {{ padding: 9px 14px; border-bottom: 1px solid #EEF2F7; vertical-align: top; }}
table.facts tr:last-child td {{ border-bottom: none; }}
table.facts td.fk {{ color:{INK}; width: 50%; }}
table.facts td.fk small {{ display:block; color:{INK_FAINT}; font-size:.78rem; line-height:1.4; margin-top:2px; }}
table.facts td.fv {{ font-weight:600; color:{INK}; font-variant-numeric: tabular-nums; width: 24%; }}
table.facts td.fs {{ color:{CITE}; font-size:.78rem; width: 26%; line-height:1.5; }}
.fv-yes {{ color:{SUCCESS} !important; }} .fv-no {{ color:{DANGER} !important; }}

.cl {{ background:#FFFFFF; border:1px solid {RULE}; border-radius:12px; padding: 11px 15px; margin-bottom:8px; }}
.cl.cited {{ border-color:{CITE}; }}
.cl-head {{ display:flex; gap:10px; align-items:center; }}
.cl-id {{ font-weight:700; color:{CITE}; font-size:.88rem; }}
.cl-why {{ font-size:.78rem; color:{INK_FAINT}; }}
.cl-bar {{ margin-left:auto; width:90px; height:5px; background:#EEF2F7; border-radius:3px; overflow:hidden; }}
.cl-bar span {{ display:block; height:100%; background:{CITE}; }}
.cl-text {{ font-size:.92rem; line-height:1.6; color:#334155; margin-top:6px; }}
.cl-tag {{ font-size:.72rem; font-weight:600; color:#FFFFFF; background:{CITE}; border-radius:999px; padding:2px 8px; }}

.ruling {{ background:#FFFFFF; border:1px solid {RULE}; border-radius:16px; padding: 22px 24px 18px 24px; }}
.stamp {{ display:inline-block; transform: rotate(-3deg); border: 3px double currentColor; border-radius: 8px;
  padding: 8px 18px 6px 18px; margin: 4px 0 14px 2px; }}
.stamp-word {{ font-size: 2.1rem; font-weight: 800; letter-spacing: .01em; line-height: 1; }}
.stamp-cite {{ font-size: .86rem; font-weight: 600; margin-top: 4px; }}
.ruling-sub {{ font-size:.92rem; color:{INK_SOFT}; margin-bottom: 12px; }}
.ruling-grid {{ display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 14px; margin: 6px 0 14px 0; }}
.rk {{ font-size:.78rem; color:{INK_SOFT}; }}
.rv {{ font-size:1rem; font-weight:600; color:{INK}; font-variant-numeric: tabular-nums; }}
.conf {{ height:6px; background:#E8EDF5; border-radius:3px; margin-top:6px; overflow:hidden; }}
.conf span {{ display:block; height:100%; }}
.rationale {{ font-size:.96rem; line-height:1.65; color:#334155; border-top: 1px solid {RULE}; padding-top: 12px; margin-top: 4px; }}
.cite {{ color:{CITE}; font-weight:600; }}
.chips span {{ display:inline-block; font-size:.78rem; font-weight:600; padding:3px 9px; border-radius:999px;
  margin: 2px 4px 2px 0; background:#EEF3FF; color:{CITE}; border:1px solid #D6E2FF; }}
.chips span.ev {{ background:#F1F5F9; color:{INK}; border-color:{RULE}; padding:3px 9px; box-shadow:none; }}
.check {{ font-size:.88rem; padding: 10px 13px; border-radius: 10px; margin-top: 12px; line-height:1.45; }}

.trace {{ counter-reset: step; margin: 0; padding: 0; list-style: none; }}
.trace li {{ position: relative; padding: 8px 0 8px 36px; border-bottom: 1px solid #EEF2F7; font-size:.88rem; }}
.trace li:before {{ counter-increment: step; content: counter(step); position:absolute; left:0; top:8px;
  width:24px; height:24px; border-radius:50%; background:#EEF3FF; color:{CITE}; font-size:.75rem;
  font-weight:700; display:flex; align-items:center; justify-content:center; }}
.trace li.stop:before {{ background:{CITE}; color:#FFFFFF; }}
.trace .tq {{ color:{INK}; }} .trace .ta {{ color:{INK_SOFT}; }} .trace .tc {{ color:{CITE}; font-weight:600; }}

.pipe {{ display:grid; grid-template-columns: repeat(5, minmax(0,1fr)); gap: 0; margin: 10px 0 8px 0;
  border:1px solid {RULE}; border-radius:16px; overflow:hidden; background:#FFFFFF; }}
.pipe div {{ padding: 16px 16px 18px 16px; border-right: 1px solid {RULE}; }}
.pipe div:last-child {{ border-right: none; }}
.pipe b {{ display:inline-flex; width:24px; height:24px; border-radius:50%; background:#EEF3FF; color:{CITE};
  font-size:.78rem; align-items:center; justify-content:center; margin-bottom:8px; }}
.pipe strong {{ display:block; font-size:.98rem; color:{INK}; margin-bottom:4px; }}
.pipe span {{ font-size:.84rem; color:{INK_SOFT}; line-height:1.45; }}
.big {{ font-size: 2.3rem; font-weight: 800; color:{INK}; letter-spacing:-.03em; line-height:1; font-variant-numeric: tabular-nums; }}
.big-l {{ font-size: .86rem; color:{INK_SOFT}; margin-top: 6px; line-height:1.4; }}
.note {{ font-size:.88rem; color:{INK_SOFT}; background:#FFFFFF; border:1px solid {RULE}; border-left:3px solid {CITE};
  padding: 10px 14px; border-radius: 10px; line-height:1.5; }}

/* ---------------- Streamlit widgets */
[data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="textarea"],
[data-testid="stMain"] [data-baseweb="select"] > div, [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"],
[data-testid="stMain"] [data-testid="stTextInputRootElement"], [data-testid="stMain"] [data-testid="stTextAreaRootElement"],
[data-testid="stMain"] [data-testid="stNumberInputContainer"], [data-testid="stMain"] [data-testid="stDateInput"] [data-baseweb="input"] {{
  background:#FFFFFF !important; border:1px solid #D7DEE9 !important; border-radius:10px !important; }}
[data-testid="stMain"] [data-testid="stTextInputRootElement"]:focus-within,
[data-testid="stMain"] [data-testid="stTextAreaRootElement"]:focus-within,
[data-testid="stMain"] [data-testid="stNumberInputContainer"]:focus-within {{
  border-color:{ACCENT} !important; box-shadow: 0 0 0 3px #DBE7FF; }}
[data-testid="stMain"] [data-testid="stSelectbox"] input {{ color:{INK} !important; -webkit-text-fill-color:{INK} !important; }}
[data-testid="stMain"] [data-testid="stSelectbox"] [role="group"] button {{ color:{INK_SOFT} !important; }}
[data-testid="stMain"] [data-baseweb="input"] input, [data-testid="stMain"] textarea {{ background:#FFFFFF !important; }}
[data-testid="stMain"] label p {{ font-weight:600; color:{TEXT}; font-size:.9rem; }}
[data-testid="stForm"] {{ background:#FFFFFF; border:1px solid {BORDER}; border-radius:16px; padding: 20px 22px; }}
div[data-testid="stMetricValue"] {{ font-size: 1.5rem; color:{INK}; }}
div[data-testid="stMetricLabel"] p {{ color:{INK_SOFT}; }}
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {{
  border-radius:10px; font-weight:600; border:1px solid #D7DEE9; min-height: 42px; }}
button[kind="primary"], button[kind="primaryFormSubmit"] {{ background:{ACCENT} !important; border-color:{ACCENT} !important;
  box-shadow: 0 4px 12px rgba(37,99,235,.25); }}
button[kind="primary"] p, button[kind="primaryFormSubmit"] p {{ color:#FFFFFF !important; }}
button[kind="primary"]:hover, button[kind="primaryFormSubmit"]:hover {{ background:#1D4ED8 !important; }}
button[kind="primary"]:disabled {{ background:#E2E8F0 !important; border-color:{RULE} !important; box-shadow:none; }}
button[kind="primary"]:disabled p {{ color:{INK_FAINT} !important; }}
.stTabs [data-baseweb="tab"] p {{ font-weight: 600; }}
[data-testid="stExpander"] details {{ background:#FFFFFF; border:1px solid {BORDER}; border-radius:14px; }}
[data-testid="stExpander"] summary p {{ font-weight:600; }}

@media (max-width: 1100px) {{
  .metrics {{ grid-template-columns: 1fr 1fr; }}
  .hero-art {{ display:none; }}
}}
@media (max-width: 900px) {{
  .ruling-grid {{ grid-template-columns: 1fr 1fr; }}
  .pipe {{ grid-template-columns: 1fr; }} .pipe div {{ border-right:none; border-bottom:1px solid {RULE}; }}
  .tl-mark {{ width: 100px; }}
  .hello {{ font-size: 2rem; }}
  .stepper .ss {{ display:none; }} .step .sl {{ font-size:.8rem; }}
  .donut-wrap {{ flex-direction:column; align-items:flex-start; }}
}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def esc(value: Any) -> str:
    return html.escape(str(value if value is not None else ""))


def md(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


# ---------------------------------------------------------------- chrome

def brand() -> None:
    md(f'<div class="brand">{icon("scale", 40, "#FFFFFF")}<div><div class="brand-name">DISPUTE AI</div>'
       '<div class="brand-sub">AI-Assisted Dispute Adjudication</div></div></div>')


def status(label: str, ok: bool, note: str = "") -> None:
    colour = SUCCESS if ok else "#94A3B8"
    md(f'<div class="status"><i style="background:{colour}"></i>{esc(label)}'
       f'<span style="margin-left:auto;color:{MUTED}">{esc(note)}</span></div>')


def side_status(label: str, online: bool) -> None:
    md(f'<div class="side-pill{"" if online else " off"}"><i></i>{esc(label)}</div>')


def side_card(title: str, body: str) -> None:
    md(f'<div class="side-card">{icon("spark", 22, "#93C5FD")}<b>{esc(title)}</b><span>{esc(body)}</span></div>')


def topbar(crumbs: Sequence[str], chip: str = "", chip_ok: bool = True) -> None:
    parts = [f'<span class="crumb">{icon("home", 17)}']
    for i, crumb in enumerate(crumbs):
        last = i == len(crumbs) - 1
        parts.append(f'<span class="sep">›</span>{"<b>" if last else "<span>"}{esc(crumb)}{"</b>" if last else "</span>"}')
    parts.append("</span>")
    if chip:
        parts.append(f'<span class="chip"><i style="background:{SUCCESS if chip_ok else WARNING}"></i>{esc(chip)}</span>')
    md(f'<div class="topbar">{"".join(parts)}</div>')


def card_header(title: str, icon_name: str, sub: str = "", right: str = "") -> str:
    """Header markup for a card; returned so it can be joined with the card body."""
    return (f'<div class="card-h"><span class="ico">{icon(icon_name)}</span><div><div class="t">{esc(title)}</div>'
            + (f'<div class="s">{esc(sub)}</div>' if sub else "") + "</div>"
            + (f'<span class="r">{right}</span>' if right else "") + "</div>")


def card(title: str, icon_name: str, body: str, sub: str = "", right: str = "") -> None:
    md(f'<div class="card">{card_header(title, icon_name, sub, right)}{body}</div>')


def badge(text: str, kind: str = "none") -> str:
    return f'<span class="badge b-{kind}"><i></i>{esc(text)}</span>'


DECISION_BADGE = {"APPROVE": "ok", "REJECT": "bad", "ESCALATE": "warn"}


def decision_badge(decision: Optional[str]) -> str:
    if not decision:
        return badge("Not yet ruled", "none")
    return badge(RULING.get(decision, {}).get("word", decision), DECISION_BADGE.get(decision, "info"))


def metric_card(value: str, label: str, icon_name: str, note: str = "", delta: str = "",
                tint: str = "#EEF3FF", colour: str = ACCENT) -> str:
    return (f'<div class="metric"><div class="top"><span class="ico" style="background:{tint};color:{colour}">'
            f'{icon(icon_name, 22)}</span>' + (f'<span class="delta">{esc(delta)}</span>' if delta else "")
            + f'</div><div class="v">{esc(value)}</div><div class="l">{esc(label)}</div>'
            + (f'<div class="n">{esc(note)}</div>' if note else "") + "</div>")


def stepper(steps: Sequence[Tuple[str, str]], current: int, done: Optional[Sequence[int]] = None) -> None:
    """Horizontal progress indicator. `current` is 0-based; `done` defaults to every earlier step."""
    finished = set(range(current)) if done is None else set(done)
    cells = []
    for i, (label, sub) in enumerate(steps):
        state = "done" if i in finished else "active" if i == current else "todo"
        mark = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="3.2" '
                'stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
                if state == "done" else str(i + 1))
        cells.append(f'<div class="step {state}"><div class="dot">{mark}</div><div class="sl">{esc(label)}</div>'
                     f'<div class="ss">{esc(sub)}</div></div>')
    md(f'<div class="stepper">{"".join(cells)}</div>')


def donut(parts: Sequence[Tuple[str, int, str]], centre_value: str, centre_label: str) -> str:
    total = sum(n for _, n, _ in parts) or 1
    stops, at = [], 0.0
    for _, n, colour in parts:
        stops.append(f"{colour} {at:.2f}% {at + 100 * n / total:.2f}%")
        at += 100 * n / total
    legend = "".join(f'<div><i style="background:{colour}"></i>{esc(name)} ({n})<em>{n / total:.0%}</em></div>'
                     for name, n, colour in parts)
    return (f'<div class="donut-wrap"><div class="donut" style="background:conic-gradient({", ".join(stops)})">'
            f'<div class="donut-hole"><b>{esc(centre_value)}</b><span>{esc(centre_label)}</span></div></div>'
            f'<div class="legend">{legend}</div></div>')


def quota_meter(label: str, fraction: float, reset_text: str, sub: str = "") -> None:
    """One usage bar in the style of the Claude usage panel: label, reset time, percent."""
    pct = max(0.0, min(1.0, fraction))
    colour = "#E5484D" if pct >= 0.9 else "#E8A23B" if pct >= 0.7 else "#5B8DEF"
    md(f'<div class="quota-row"><div class="quota-top"><span class="q-label">{esc(label)}</span>'
       f'<span class="q-reset">{esc(reset_text)}</span><span class="q-pct">{pct:.0%}</span></div>'
       f'<div class="quota-bar"><i style="width:{pct * 100:.1f}%;background:{colour}"></i></div>'
       + (f'<div class="quota-sub">{esc(sub)}</div>' if sub else "") + '</div>')


def page_header(title: str, lede: str = "") -> None:
    md(f'<div class="page-title">{esc(title)}</div>')
    if lede:
        md(f'<div class="page-lede">{esc(lede)}</div>')


def stage(number: int, title: str, note: str = "") -> None:
    md(f'<div class="stage"><span class="stage-n">{number}</span><span class="stage-t">{esc(title)}</span>'
       f'<span class="stage-note">{esc(note)}</span></div>')


def subhead(text: str) -> None:
    md(f'<div class="subhead">{esc(text)}</div>')


def note(text: str) -> None:
    md(f'<div class="note">{text}</div>')


# ---------------------------------------------------------------- helpers

def parse_ts(value: Optional[str]) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def when(value: Optional[str]) -> str:
    moment = parse_ts(value)
    return moment.strftime("%d %b, %H:%M") if moment else ""


def money(value: Optional[float]) -> str:
    return "—" if value is None else f"₹{value:,.0f}" if float(value).is_integer() else f"₹{value:,.2f}"


def linkify_clauses(text: str) -> str:
    import re
    return re.sub(r"(SLA-(?:GEN|DEF|DG|COD|PRI)-\d{2})", r'<span class="cite">\1</span>', esc(text))


def chips(values: Iterable[str], kind: str = "") -> str:
    values = [v for v in values if v]
    if not values:
        return '<span class="muted">none</span>'
    return '<div class="chips">' + "".join(f'<span class="{kind}">{esc(v)}</span>' for v in values) + "</div>"


# ---------------------------------------------------------------- case

def case_header(case: Dict[str, Any]) -> None:
    order = case.get("order", {})
    kind = "Damaged goods" if case.get("dispute_type") == "DAMAGED_GOODS" else "COD mismatch"
    cells = [
        ("Dispute", kind),
        ("Product", order.get("product_name") or "—"),
        ("Order value", money(order.get("order_value_inr"))),
    ]
    if order.get("order_total_cod_inr") is not None:
        cells.append(("COD due", money(order.get("order_total_cod_inr"))))
    if order.get("city"):
        cells.append(("City", order["city"]))
    body = "".join(f'<div class="case-kv"><span class="case-k">{esc(k)}</span>'
                   f'<span class="case-v">{esc(v)}</span></div>' for k, v in cells)
    md(f'<div class="case-head"><div class="case-id">{esc(case.get("case_id"))}</div>{body}</div>')


def timeline(case: Dict[str, Any], facts: Dict[str, Any]) -> None:
    md(timeline_html(case, facts))


def timeline_html(case: Dict[str, Any], facts: Dict[str, Any]) -> str:
    """Pickup → delivery → first report, against the applicable reporting window."""
    from backend.evidence_extraction.case_loader import evidence_items

    items = evidence_items(case)
    pod = next((i for i in items if i.get("type") == "POD"), None)
    pod_ts = parse_ts(pod.get("timestamp_ist")) if pod else None
    customer = [parse_ts(i.get("timestamp_ist")) for i in items if i.get("_section") == "customer_evidence"]
    customer = [t for t in customer if t]
    claim_ts = min(customer) if customer else None
    pickup_ts = None
    for item in items:
        if item.get("pickup_timestamp_ist"):
            pickup_ts = parse_ts(item["pickup_timestamp_ist"])
    window_h = (facts.get("reporting_window_h") or {}).get("value")
    hours = (facts.get("hours_to_report") or {}).get("value")

    if not pod_ts or not claim_ts or not window_h:
        return ""

    deadline = pod_ts + timedelta(hours=window_h)
    start = pickup_ts or pod_ts - timedelta(hours=12)
    end = max(claim_ts, deadline)
    span = (end - start).total_seconds() or 1.0
    pad = 0.07

    def x(moment: datetime) -> float:
        return round(100 * (pad + (1 - 2 * pad) * (moment - start).total_seconds() / span), 2)

    within = claim_ts <= deadline
    claim_colour = RULING["APPROVE"]["ink"] if within else RULING["REJECT"]["ink"]
    window_label = f"{window_h / 24:.0f}-day window" if window_h > 48 else f"{window_h:.0f}-hour window"

    parts = ['<div class="tl"><div class="tl-axis"></div>',
             f'<div class="tl-window" style="left:{x(pod_ts)}%;width:{x(deadline) - x(pod_ts)}%"></div>']

    def mark(moment: datetime, label: str, colour: str, up: bool = False) -> None:
        parts.append(f'<div class="tl-mark{" up" if up else ""}" style="left:{x(moment)}%">'
                     f'<div class="tl-dot" style="background:{colour}"></div>'
                     f'<div><div class="tl-lab">{esc(label)}</div>'
                     f'<div class="tl-sub">{esc(moment.strftime("%d %b %H:%M"))}</div></div></div>')

    if pickup_ts:
        mark(pickup_ts, "Picked up", INK_FAINT)
    mark(pod_ts, "Delivered", INK)
    mark(deadline, f"{window_label[0].upper()}{window_label[1:]} closes", INK_FAINT)
    mark(claim_ts, "Customer reports", claim_colour, up=True)
    parts.append("</div>")
    verdict = "inside" if within else "outside"
    parts.append(f'<div class="tl-caption">Reported <b>{hours:.1f} hours</b> after delivery, '
                 f'<b style="color:{claim_colour}">{verdict}</b> the {esc(window_label)}.</div>')
    return "".join(parts)


def evidence_card(item: Dict[str, Any], cited: Sequence[str] = ()) -> str:
    is_cited = item.get("evidence_id") in set(cited)
    body = item.get("text") or item.get("note") or ""
    meta = []
    if item.get("status"):
        meta.append(f"Status {item['status'].lower()}")
    if item.get("amount_collected_inr") is not None:
        meta.append(f"Amount recorded {money(item['amount_collected_inr'])}")
    if item.get("image_quality"):
        meta.append(f"Image {item['image_quality']}")
    if item.get("otp_confirmed") is not None:
        meta.append("OTP confirmed" if item["otp_confirmed"] else "No OTP")
    if item.get("pickup_timestamp_ist"):
        meta.append(f"Picked up {when(item['pickup_timestamp_ist'])}")

    out = [f'<div class="ev{" cited" if is_cited else ""}"><div class="ev-head">',
           f'<span class="ev-id">{esc(item.get("evidence_id"))}</span>',
           f'<span class="ev-type">{esc(str(item.get("type", "")).replace("_", " ").capitalize())}</span>',
           '<span class="ev-cited">relied on</span>' if is_cited else "",
           f'<span class="ev-when">{esc(when(item.get("timestamp_ist")))}</span></div>']
    if body:
        out.append(f'<div class="ev-body">{esc(body)}</div>')
    if item.get("photo_description"):
        out.append(f'<div class="ev-img">Photo shows: {esc(item["photo_description"])}</div>')
    if meta:
        out.append(f'<div class="ev-meta">{esc("; ".join(meta))}</div>')
    if item.get("reliability_note"):
        out.append(f'<div class="ev-flag">{esc(item["reliability_note"])}</div>')
    out.append("</div>")
    return "".join(out)


def facts_table(rows: List[Dict[str, Any]]) -> None:
    body = []
    for row in rows:
        value = row["value"]
        cls = "fv-yes" if value == "yes" else "fv-no" if value == "no" else ""
        detail = f'<small>{esc(row["detail"])}</small>' if row["detail"] else ""
        sources = "<br>".join(esc(x.strip()) for x in row["sources"].split(",")) if row["sources"] != "—" else ""
        body.append(f'<tr><td class="fk">{esc(row["fact"])}{detail}</td><td class="fv {cls}">{esc(value)}</td>'
                    f'<td class="fs">{sources}</td></tr>')
    md(f'<table class="facts">{"".join(body)}</table>')


def clause_body(text: str) -> str:
    import re
    text = re.sub(r"^\*\*SLA-[A-Z]+-\d+\.\*\*\s*", "", text.strip())
    text = re.sub(r"\*\*?([^*]+)\*\*?", r"\1", text).strip()
    return re.sub(r"\s*-{3,}$", "", text)  # section dividers from the policy markdown


def clause_card(item,cited_ids: Sequence[str], max_score: float, primary: str = "") -> str:
    cid = item.clause_id
    width = 0 if not max_score else max(4, int(100 * item.score / max_score))
    tag = '<span class="cl-tag">governing</span>' if cid == primary else (
        '<span class="cl-tag" style="background:#5A6B91">cited</span>' if cid in cited_ids else "")
    text = clause_body(item.clause.text)
    return (f'<div class="cl{" cited" if cid in cited_ids else ""}"><div class="cl-head">'
            f'<span class="cl-id">{esc(cid)}</span>{tag}<span class="cl-why">{esc(item.reason)}</span>'
            f'<span class="cl-bar"><span style="width:{width}%"></span></span></div>'
            f'<div class="cl-text">{esc(text[:420])}{"…" if len(text) > 420 else ""}</div></div>')


def ruling_card(result, show_engine: bool = True) -> None:
    style = RULING.get(result.decision, {"ink": INK_SOFT, "wash": "#EEF0F4", "word": result.decision,
                                         "sub": "Unrecognised decision"})
    resolution = RESOLUTION_WORDS.get(result.resolution_type, result.resolution_type or "—")
    refund = money(result.refund_amount_inr) if result.refund_amount_inr else "—"
    conf = max(0.0, min(1.0, float(result.confidence or 0)))
    engine = "Rules engine" if result.engine == "rules" else result.model
    md(f'''<div class="ruling">
<div class="stamp" style="color:{style["ink"]};background:{style["wash"]}">
  <div class="stamp-word">{esc(style["word"])}</div>
  <div class="stamp-cite">under {esc(result.primary_clause_id or "—")}</div></div>
<div class="ruling-sub">{esc(style["sub"])}{f" — decided by {esc(engine)}" if show_engine else ""}</div>
<div class="ruling-grid">
  <div><div class="rk">Resolution</div><div class="rv">{esc(resolution)}</div></div>
  <div><div class="rk">Refund</div><div class="rv">{esc(refund)}</div></div>
  <div><div class="rk">Confidence</div><div class="rv">{conf:.0%}</div>
    <div class="conf"><span style="width:{conf * 100:.0f}%;background:{style["ink"]}"></span></div></div>
</div>
<div class="rk">Also relied on</div>{chips(result.supporting_clause_ids)}
<div class="rk" style="margin-top:8px">Evidence cited</div>{chips(result.evidence_ids_used, "ev")}
<div class="rationale">{linkify_clauses(result.rationale)}</div>
</div>''')


def cross_check(result) -> None:
    check = result.cross_check or {}
    if not check:
        return
    if check.get("agrees"):
        md(f'<div class="check" style="background:#E8F3EC;color:#1E5C3C">The rules engine reaches the same '
           f'decision ({esc(check.get("rules_decision"))} under {esc(check.get("rules_primary_clause_id"))}).</div>')
    else:
        md(f'<div class="check" style="background:#F8EFE2;color:#7A4A0E"><b>Needs a second look.</b> The rules '
           f'engine decides {esc(check.get("rules_decision"))} under {esc(check.get("rules_primary_clause_id"))}; '
           f'the model decided {esc(result.decision)}. Disagreements are where human review adds the most.</div>')


def trace_list(trace: List[Dict[str, str]]) -> None:
    if not trace:
        md('<div class="muted">No reasoning steps recorded.</div>')
        return
    rows = []
    for step in trace:
        clause = f'<span class="tc">{esc(step.get("clause"))}</span> ' if step.get("clause") else ""
        stop = " stop" if step.get("outcome") == "stop" else ""
        rows.append(f'<li class="{stop}">{clause}<span class="tq">{esc(step.get("question"))}</span><br>'
                    f'<span class="ta">{esc(step.get("answer"))}</span></li>')
    md(f'<ol class="trace">{"".join(rows)}</ol>')


def big_number(value: str, label: str) -> None:
    md(f'<div class="big">{esc(value)}</div><div class="big-l">{esc(label)}</div>')


def mini_ruling(result, title: str) -> None:
    style = RULING.get(result.decision, {"ink": INK_SOFT, "wash": "#EEF0F4", "word": result.decision})
    refund = f", refund {money(result.refund_amount_inr)}" if result.refund_amount_inr else ""
    md(f'<div class="ruling" style="padding:16px 18px"><div class="rk">{esc(title)}</div>'
       f'<div class="stamp" style="color:{style["ink"]};background:{style["wash"]};margin:8px 0 8px 2px">'
       f'<div class="stamp-word" style="font-size:1.6rem">{esc(style["word"])}</div>'
       f'<div class="stamp-cite">under {esc(result.primary_clause_id)}</div></div>'
       f'<div class="muted">{esc(RESOLUTION_WORDS.get(result.resolution_type, result.resolution_type))}'
       f'{esc(refund)}</div></div>')
