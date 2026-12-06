# 3 · Models — what makes the decisions

No model weights are stored in this repository. The project uses three kinds of model:

| Model | Where it runs | Where it is used in the code |
|---|---|---|
| **LLMs** — `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b` | Groq's servers, called through an API (key in `.env`) | `models/llm/` (providers) ← called by `backend/reasoning_engine/adjudicator.py` |
| **Rules engine** — the SLA written as a decision tree | Locally, plain Python; no training | `models/rules_engine.py` |
| **Embedding model** — `sentence-transformers/all-MiniLM-L6-v2` | Locally; downloaded on first launch (~30 s) | loaded in `backend/clause_matching/clause_retrieval.py` |

## Files

- `llm/provider.py` — the common interface every provider implements, the provider registry and model list.
- `llm/groq_provider.py` — calls Groq (OpenAI-compatible API); retries invalid-JSON replies.
- `llm/anthropic_provider.py` — Claude provider, kept but switched off (`DISABLED_PROVIDERS`).
- `llm/quota.py` — tracks Groq rate limits for the usage meter on the Settings page.
- `rules_engine.py` — **frozen** at git tag `rules-engine-frozen-v1`, before the held-out cases were
  written. It is the offline decision maker and the cross-check for every LLM ruling.
  `tests/test_models/test_rules_engine_frozen.py` proves it is unchanged since the freeze apart from the
  package rename of its three import lines (`src.` → `backend.`).

The LLMs are not trained or fine-tuned here. The project's contribution is around them: source-linked
fact extraction, clause retrieval, a structured prompt, the rules-engine cross-check and safeguards.
