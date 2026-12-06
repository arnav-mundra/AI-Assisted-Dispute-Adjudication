# AI-Assisted Dispute Adjudication for D2C Delivery Operations

Academic research project investigating whether an LLM-based reasoning system can
resolve **damaged-goods** and **COD (cash-on-delivery) mismatch** disputes in D2C
e-commerce — using unstructured evidence (chat/email), structured evidence
(pickup/delivery timestamps, logs), and SLA policy text — as accurately and
consistently as a human support agent.

## Research Question

Can an LLM-based reasoning system resolve D2C damaged-goods and COD-mismatch
disputes — grounded in SLA clauses and multi-source evidence — as accurately and
consistently as a human adjudicator, and where does it succeed/fail?

## Quick Start

```bash
python -m venv venv
venv\Scripts\activate                 # Windows;  source venv/bin/activate elsewhere
pip install -r requirements.txt
copy .env.example .env                # add GROQ_API_KEY to use the LLM (optional)

python -m streamlit run frontend/main.py   # the application
```

The application works **without any API key**: rulings then come from the deterministic
SLA rules engine, and extraction, retrieval, the what-if explorer and evaluation all run
offline. With `GROQ_API_KEY` set, the LLM decides and the rules engine cross-checks it.

Command line:

```bash
python -m backend.evaluation.run_adjudication --case DG-001                    # one case, LLM
python -m backend.evaluation.run_adjudication --case DG-001 --engine rules     # one case, offline
python -m backend.evaluation.experiment --engine rules                          # score rules engine
python -m backend.evaluation.experiment --engine rules --dataset counterfactual
python -m backend.evaluation.experiment --engine llm --all-styles              # Phase 4 prompt grid
python -m backend.evaluation.counterfactuals                                    # rebuild stress set
python -m backend.validation.validate_pilot
python -m backend.evaluation.experiment --engine llm --prompt-style facts --repeats 3   # consistency
python -m backend.evaluation.experiment --engine llm --prompt-style facts --guard      # live disagreement guard
python -m backend.evaluation.analysis                                           # errors, guard, CIs -> results/reports/error_analysis.md
python scripts/results_tables.py                                            # README results table + results/reports/icaaic_summary.md
python -m backend.evaluation.retrieval_eval                                     # retrievers -> results/reports/retrieval_comparison.md
python scripts/groq_quota.py                                                # Groq rate-limit check
python -m backend.validation.agreement export --dataset pilot                   # blind second-labeller CSV
python -m backend.validation.agreement compare --dataset pilot --second <filled.csv>   # Cohen's kappa
python -m backend.validation.heldout_labels compare                             # held-out: A vs B kappa, adjudication sheet
python -m backend.validation.heldout_labels finalize                            # held-out: final labels
python -m pytest
```

Scored runs are written to `results/runs/` and appear in the app's Reports page.

## Project Structure

The repository is arranged by the kind of file. Folder numbers are the order to read them in.

```
AI-Assisted-Dispute-Adjudication/
│
├── frontend/                         1 · FRONTEND — the Streamlit web app
│   ├── main.py                       #   entry point: sidebar navigation, top bar, run settings
│   ├── screens/                      #   one module per page in the sidebar
│   │   ├── overview_page.py          #     dashboard: metrics, cases table, insights
│   │   ├── new_dispute_page.py       #     5-step form to enter a new dispute
│   │   ├── case_history_page.py      #     every case on file: search, filter, sort
│   │   ├── analysis_page.py          #     AI analysis: evidence, rules, recommendation, reasoning
│   │   ├── whatif_page.py            #     change one fact, watch the ruling change
│   │   ├── reports_page.py           #     evaluation results and charts
│   │   ├── policy_page.py            #     the 29 SLA clauses, searchable
│   │   └── settings_page.py          #     engine, model, prompt, safeguards, retrieval, usage
│   └── components/                   #   shared UI building blocks
│       ├── theme.py                  #     design system: colours, CSS, cards, stepper, icons
│       ├── assessment.py             #     evidence assessment + party statements (from facts)
│       ├── quota_panel.py            #     Groq usage meter
│       └── run_settings.py           #     the Settings object every page receives
│
├── backend/                          2 · BACKEND — the adjudication pipeline, in pipeline order
│   ├── evidence_extraction/          #   ① load a case, extract source-linked facts
│   │   ├── case_loader.py
│   │   ├── extractor.py
│   │   └── manual_case.py            #     builds a case from the New dispute form
│   ├── clause_matching/              #   ② find the SLA clauses that apply
│   │   ├── sla_clauses.py            #     parses docs/sla_policy.md into clauses
│   │   └── clause_retrieval.py       #     lexical, BM25, dense and hybrid retrieval
│   ├── reasoning_engine/             #   ③ decide the case
│   │   ├── adjudicator.py            #     builds the prompt, calls the LLM, validates the JSON ruling
│   │   ├── safeguards.py             #     escalate on disagreement / low confidence
│   │   └── result.py                 #     the Adjudication result object
│   ├── evaluation/                   #   ④ score the system against reference rulings
│   │   ├── experiment.py, metrics.py, datasets.py, analysis.py
│   │   ├── counterfactuals.py, retrieval_eval.py, run_adjudication.py
│   ├── validation/                   #   ⑤ label quality: pilot checks, blind case views, kappa
│   └── config/                       #   file paths and API-key loading
│
├── models/                           3 · MODELS — what makes the decisions (see models/README.md)
│   ├── llm/                          #   hosted LLM providers (Groq active, Anthropic off) + quota
│   └── rules_engine.py               #   deterministic SLA decision tree, frozen before the held-out set
│
├── data/                             4 · DATA — cases and reference labels (JSON / CSV)
│   ├── raw/pilot/, raw/heldout/      #   10 pilot + 34 held-out cases (model input)
│   ├── synthetic/counterfactual/     #   16 counterfactual stress cases + labels
│   ├── synthetic/drafts/             #   unlabelled draft cases
│   ├── labeled/pilot/, labeled/heldout/  # ground truth, annotator sheets, agreement report
│   └── design_intent/                #   case writer's notes (kept away from annotators)
│
├── results/                          5 · RESULTS — outputs of the experiments
│   ├── runs/                         #   one JSON per scored run (read by the app)
│   ├── figures/                      #   charts used in the paper
│   ├── reports/                      #   error analysis, significance, retrieval comparison, audit
│   └── scratch/                      #   local usage log and ad-hoc runs (not in git)
│
├── scripts/                          6 · SCRIPTS — command-line tools run by hand
│   ├── run_configs.py                #   run the experiment grid
│   ├── results_tables.py, plot_figures.py, significance.py, run_audit.py
│   └── groq_quota.py                 #   check Groq rate limits
│
├── tests/                            7 · TESTS — 124 offline tests, grouped like the code
│   ├── test_frontend/, test_backend/, test_models/, test_data/, test_evaluation/
│   └── conftest.py
│
│                                     8 · CONFIG — at the repo root, where the tools look for it
├── requirements.txt                  #   dependencies (requirements-ml.txt: optional embeddings)
├── .streamlit/config.toml            #   app theme and toolbar
├── .env.example                      #   API-key template (the real .env is never committed)
├── pytest.ini, .python-version, .gitignore
├── app/main.py                       #   deployment shim: Streamlit Cloud still starts here
│
├── docs/                             9 · DOCS — design documents and the paper
│   ├── sla_policy.md                 #   the SLA itself: 29 clauses every ruling cites
│   ├── phase0/, phase1/, phase2/     #   schemas, protocols, checklists, scenario matrix
│   ├── paper/pic2026/                #   scripts that build the PIC 2026 camera-ready paper
│   └── DEPLOYMENT.md
└── README.md
```

## Pipeline

```
case evidence ─► evidence extraction ─► clause retrieval ─► reasoning engine ─► validation ─► ruling
                 (source-linked facts)   (hybrid + fact      (LLM, 3 prompt      (grounding     + rules
                                          triggers)           styles)             checks)        cross-check
```

| Stage | Module | What it does |
|---|---|---|
| Evidence extraction | `backend/evidence_extraction/extractor.py` | Reads chat/email, agent statements, PoD photo descriptions, delivery and cash logs into typed facts (reporting window, PoD state with negation handling, damage specificity, unboxing, hub exceptions, COD amounts). Every fact names the evidence IDs it came from. |
| Clause retrieval | `backend/clause_matching/clause_retrieval.py` | Lexical, BM25, optional dense embeddings, and a hybrid (reciprocal-rank fusion) that adds clauses whose trigger condition an extracted fact satisfies. Priority rules, eligibility gates and cross-references are always added. |
| Reasoning engine | `backend/reasoning_engine/adjudicator.py` | One LLM call per case, in one of three prompting styles: `zero_shot`, `facts` (adds the extracted facts) and `cot` (facts + recorded analysis steps). Output is a validated JSON ruling. |
| Rules engine | `models/rules_engine.py` | The SLA as an explicit decision procedure over the extracted facts, with a step-by-step trace. Used as the offline fallback, a research baseline, and a cross-check on every LLM ruling. |
| Evaluation | `backend/evaluation/metrics.py`, `experiment.py` | Decision accuracy, macro-F1, escalation recall/precision, clause P/R/F1, primary-clause accuracy, resolution and refund accuracy, decisive-evidence recall, grounding-violation rate, Brier score, rules agreement; majority-class and random baselines. |

Guarantees that hold today:

- **No hard-coded outcomes.** No case ID maps to a decision anywhere — not in the
  extractor, the retriever, the rules engine or the prompts.
- **No ground-truth leakage.** `build_case_view` raises if a label reaches a prompt, the
  adjudication view never imports the labels, and labels are joined to predictions only
  after a run completes. Tests assert all three.
- **Grounded citations.** Clause and evidence IDs returned by the model are checked against
  the SLA and the case. Unverifiable citations trigger one repair round-trip and are then
  surfaced as validation notes, never silently accepted.
- **Procedural clauses are not scored.** `SLA-PRI-02` ("every ruling must cite a clause")
  is excluded from clause scoring on both sides, so COD-005's label no longer penalises a
  model for following the instruction not to cite it. The frozen label file is unchanged.

## Results

Generated from `results/runs/` by `python scripts/results_tables.py`. Citable tables with run
IDs are in `results/reports/icaaic_summary.md`. The 95% intervals are wide at these sample sizes.

<!-- results:start -->

**Pilot**

| Configuration | n | Decision acc. | 95% Wilson CI | Escalation recall | Clause F1 | Refund acc. | Grounding violations |
|---|---|---|---|---|---|---|---|
| Rules engine | 10 | 100% | 72%–100% | 100% | 82% | 100% | 0 |
| gpt-oss-120b · zero_shot | 10 | 80% | 49%–94% | 33% | 58% | 75% | 0 |
| gpt-oss-120b · facts | 10 | 80% | 49%–94% | 33% | 59% | 75% | 0 |
| gpt-oss-120b · cot | 10 | 80% | 49%–94% | 33% | 57% | 75% | 0 |
| gpt-oss-120b · cot | 10 | 80% | 49%–94% | 33% | 58% | 75% | 0 |
| gpt-oss-120b · cot | 10 | 80% | 49%–94% | 33% | 58% | 75% | 0 |
| gpt-oss-120b · cot | 10 | 90% | 60%–98% | 67% | 59% | 75% | 0 |
| gpt-oss-120b · cot · full context | 10 | 90% | 60%–98% | 67% | 61% | 75% | 0 |
| qwen3.8-27b · zero_shot | 10 | 80% | 49%–94% | 67% | 51% | 75% | 0 |
| qwen3.8-27b · facts | 10 | 90% | 60%–98% | 67% | 49% | 100% | 0 |
| qwen3.8-27b · cot | 10 | 90% | 60%–98% | 67% | 55% | 100% | 0 |
| gpt-oss-20b · zero_shot | 10 | 70% | 40%–89% | 33% | 55% | 75% | 0 |
| gpt-oss-20b · facts | 10 | 90% | 60%–98% | 67% | 62% | 75% | 0 |
| gpt-oss-20b · cot | 10 | 90% | 60%–98% | 67% | 59% | 75% | 0 |
| Majority class (always approve) | 10 | 50% | — | 0% | — | — | — |

**Counterfactual**

| Configuration | n | Decision acc. | 95% Wilson CI | Escalation recall | Clause F1 | Refund acc. | Grounding violations |
|---|---|---|---|---|---|---|---|
| Rules engine | 16 | 100% | 81%–100% | 100% | 62% | 100% | 0 |
| gpt-oss-120b · zero_shot | 16 | 81% | 57%–93% | 50% | 46% | 100% | 0 |
| gpt-oss-120b · facts | 16 | 81% | 57%–93% | 75% | 44% | 100% | 0 |
| gpt-oss-120b · cot | 16 | 81% | 57%–93% | 75% | 44% | 100% | 0 |
| gpt-oss-120b · cot · full context | 16 | 75% | 51%–90% | 50% | 43% | 100% | 0 |
| qwen3.8-27b · zero_shot | 16 | 69% | 44%–86% | 75% | 38% | 100% | 0 |
| qwen3.8-27b · facts | 16 | 94% | 72%–99% | 100% | 41% | 100% | 0 |
| qwen3.8-27b · cot | 16 | 69% | 44%–86% | 50% | 39% | 100% | 0 |
| gpt-oss-20b · zero_shot | 16 | 75% | 51%–90% | 25% | 45% | 100% | 0 |
| gpt-oss-20b · facts | 16 | 62% | 39%–82% | 25% | 40% | 100% | 0 |
| gpt-oss-20b · cot | 16 | 69% | 44%–86% | 25% | 39% | 100% | 0 |
| Majority class (always reject) | 16 | 44% | — | 0% | — | — | — |

**Heldout**

| Configuration | n | Decision acc. | 95% Wilson CI | Escalation recall | Clause F1 | Refund acc. | Grounding violations |
|---|---|---|---|---|---|---|---|
| Rules engine | 34 | 59% | 42%–74% | 43% | 50% | 33% | 0 |
| gpt-oss-120b · facts | 34 | 65% | 48%–79% | 29% | 59% | 78% | 0 |
| gpt-oss-120b · cot | 34 | 71% | 54%–83% | 29% | 55% | 67% | 0 |
| qwen3.8-27b · zero_shot | 34 | 68% | 51%–81% | 71% | 53% | 67% | 0 |
| qwen3.8-27b · facts | 34 | 79% | 63%–90% | 71% | 55% | 78% | 0 |
| qwen3.8-27b · cot | 34 | 62% | 45%–76% | 43% | 52% | 78% | 0 |
| gpt-oss-20b · cot | 34 | 59% | 42%–74% | 0% | 52% | 56% | 0 |
| Majority class (always approve) | 34 | 47% | — | 0% | — | — | — |

<!-- results:end -->

Governing-clause recall on the pilot set: hybrid retrieval with fact triggers reaches
100% at k=1–4 (≈12–14 clauses in context); lexical ranking alone needs k=12 (≈17 clauses)
for 96%.

**Read these numbers carefully.** The rules engine and the fact triggers were written with
the 10 pilot cases visible, so pilot scores are in-sample. The counterfactual set was built
to be a fairer test (one SLA-relevant fact changed per case, label written from the SLA
text for that change), but its labels were written by the same team — have a second
annotator review them before reporting. Rules-engine rows reproduce without a key; LLM rows
need one. Some model and prompt-style cells are still to run: see "Not run yet" in the summary.

## Providers

Selected by model name; only providers whose key is present can run, and the UI reports
the rest as unavailable rather than failing.

| Provider | Env var | Models | State |
|---|---|---|---|
| Groq | `GROQ_API_KEY` | openai/gpt-oss-120b, qwen/qwen3.8-27b, openai/gpt-oss-20b | Active |
| Anthropic | `ANTHROPIC_API_KEY` | claude-opus-5, claude-sonnet-5, claude-haiku-4-5 | Implemented, switched off |

Anthropic is fully implemented but listed in `DISABLED_PROVIDERS` in
`models/llm/provider.py`: its models are absent from the picker and it refuses to run even
with a key set. Remove `"anthropic"` from that set to re-enable it — that is the only
change required.

Add a provider by subclassing `LLMProvider` in `models/llm/` and calling `register(...)`.
Optional `ADJUDICATION_MODEL` pins the default. Never commit `.env`.

## Build Roadmap

| Phase | Focus | Status |
|---|---|---|
| 0 | Setup, schemas, ground-truth protocol, reproducibility | Complete |
| 1 | Pilot dataset: 10 cases + frozen reference labels | Complete (pilot); second-labeller template and kappa tooling ready, labelling pending; 10 unlabelled draft cases in `data/synthetic/drafts/`; difficulty review drafted (`docs/phase1/DIFFICULTY_REVIEW.md`) |
| 1b | Held-out set: 34 new cases written after the rules-engine freeze (tag `rules-engine-frozen-v1`) | Cases, scenario matrix (`docs/phase2/SCENARIO_MATRIX_V2.md`) and blind labelling kit ready; two-annotator labelling pending. `--dataset heldout` is refused until `heldout_ground_truth.json` exists |
| 2 | Evidence extraction module | Rule-based extractor complete; spaCy/NER variant optional |
| 3 | Clause matching | Lexical, BM25, dense, hybrid + fact triggers complete; compared in `results/reports/retrieval_comparison.md` (hybrid: 100% context recall) |
| 4 | Reasoning engine: 3 prompting styles × models | Re-running with the escalation prompt fix, limited by the Groq free-tier daily budget. Done: gpt-oss-120b and qwen3.8-27b on pilot × 3 styles; gpt-oss-120b counterfactual × zero_shot; qwen3.8-27b counterfactual × cot; gpt-oss-20b pilot × cot and zero_shot. Remaining cells listed in `results/reports/icaaic_summary.md` |
| 5 | Pipeline integration | Integrated in the Streamlit app; FastAPI not started |
| 6 | Evaluation vs. baselines + human comparison | Full metric suite, baselines, counterfactual set, Wilson CIs; human comparison pending |
| 7 | Error analysis, bias/consistency testing | Error taxonomy, disagreement guard and confidence-floor analysis (`results/reports/error_analysis.md`); safeguards available live; repeat-run consistency tooling ready, repeat runs not done yet |
| 8 | Demo + report/poster finalization | Demo application complete |

## Tech Stack

- **Reasoning models:** Groq-hosted open models (active), Claude (implemented, switched off)
- **Rules engine:** explicit SLA decision procedure (pure Python)
- **Evidence extraction:** regex + lexicons with negation handling (pure Python)
- **Clause matching:** lexical + BM25 + reciprocal-rank fusion + fact triggers; optional
  Sentence-Transformers (`pip install -r requirements-ml.txt`)
- **Evaluation:** custom metrics module, Pandas, Altair
- **Safeguards:** optional LLM/rules disagreement guard and confidence floor (`backend/reasoning_engine/safeguards.py`)
- **Usage panel:** Groq rate limits and reset times in the sidebar (`models/llm/quota.py`)
- **Application:** Streamlit
