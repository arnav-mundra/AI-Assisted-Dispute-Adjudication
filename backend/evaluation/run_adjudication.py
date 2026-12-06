"""CLI runner for the vertical slice.

    python -m backend.evaluation.run_adjudication --case DG-001
    python -m backend.evaluation.run_adjudication --case DG-001 --engine rules
    python -m backend.evaluation.run_adjudication --all --prompt-style cot --out results/scratch/pilot_run.json
    python -m backend.evaluation.run_adjudication --dataset heldout --case HO-001 --engine rules

`--dataset heldout` only runs once the held-out labels are final (see
backend/validation/heldout_labels.py), so no prediction is seen before the reference exists.

For scored, saved experiment runs use `python -m backend.evaluation.experiment`.

Ground truth is loaded only to print the comparison column, after inference.
"""

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.reasoning_engine.adjudicator import PROMPT_STYLES, Adjudication, adjudicate, default_model
from backend.config.paths import ROOT
from backend.evaluation.datasets import DATASETS, load_dataset


def run_one(case: Dict[str, Any], model: str, top_k: int, engine: str = "llm",
            prompt_style: str = "facts") -> Adjudication:
    return adjudicate(case, model=model, top_k=top_k, engine=engine, prompt_style=prompt_style)


def print_result(result: Adjudication, label: Optional[Dict[str, Any]] = None) -> None:
    reference = label["decision"] if label else "—"
    match = "MATCH" if label and label["decision"] == result.decision else "DIFFERS"

    print(f"\n=== {result.case_id} ===")
    print(f"decision        : {result.decision}   (reference: {reference} -> {match})")
    print(f"primary clause  : {result.primary_clause_id}")
    print(f"supporting      : {', '.join(result.supporting_clause_ids) or '—'}")
    print(f"evidence used   : {', '.join(result.evidence_ids_used) or '—'}")
    print(f"resolution      : {result.resolution_type}"
          + (f" (₹{result.refund_amount_inr:,.2f})" if result.refund_amount_inr is not None else ""))
    print(f"confidence      : {result.confidence:.2f}")
    print(f"latency         : {result.latency_seconds}s   tokens: {result.usage}")
    print(f"rationale       : {result.rationale}")
    if result.cross_check:
        verdict = "agrees" if result.cross_check.get("agrees") else "DISAGREES"
        print(f"rules check     : {verdict} (rules engine: {result.cross_check.get('rules_decision')})")
    if result.warnings:
        print(f"warnings        : {result.warnings}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Adjudicate dispute cases from a named dataset.")
    parser.add_argument("--dataset", choices=sorted(DATASETS), default="pilot")
    parser.add_argument("--case", help="Case ID, e.g. DG-001")
    parser.add_argument("--all", action="store_true", help="Run every case in the dataset")
    parser.add_argument("--model", default=default_model())
    parser.add_argument("--top-k", type=int, default=12)
    parser.add_argument("--engine", choices=["llm", "rules", "auto"], default="llm")
    parser.add_argument("--prompt-style", choices=sorted(PROMPT_STYLES), default="facts")
    parser.add_argument("--out", help="Write results to this JSON file")
    parser.add_argument(
        "--delay", type=float, default=5.0,
        help="Seconds to wait between cases in an --all run (provider throttling).",
    )
    args = parser.parse_args()

    if not args.case and not args.all:
        parser.error("pass --case CASE_ID or --all")

    try:
        cases, labels = load_dataset(args.dataset)
    except FileNotFoundError as exc:
        parser.error(str(exc))
    cases_by_id = {case["case_id"]: case for case in cases}
    labels_by_id = {label["case_id"]: label for label in labels}
    if args.case and args.case not in cases_by_id:
        parser.error(f"unknown case '{args.case}' in dataset '{args.dataset}'")

    case_ids: List[str] = list(cases_by_id) if args.all else [args.case]

    results: List[Adjudication] = []
    failures: List[str] = []

    for index, case_id in enumerate(case_ids):
        if index:
            time.sleep(args.delay)  # free-tier providers throttle rapid sequential calls
        try:
            result = run_one(cases_by_id[case_id], args.model, args.top_k, args.engine, args.prompt_style)
        except Exception as exc:  # one bad case must not lose the whole run
            failures.append(f"{case_id}: {exc}")
            print(f"\n=== {case_id} ===\nFAILED: {exc}")
            continue
        results.append(result)
        print_result(result, labels_by_id.get(result.case_id))

    if args.all:
        agreed = sum(
            1
            for result in results
            if (label := labels_by_id.get(result.case_id)) and label["decision"] == result.decision
        )
        print(f"\nAgreement with frozen reference labels: {agreed}/{len(results)}")
        if failures:
            print(f"Cases that failed to run ({len(failures)}): {failures}")

    if args.out:
        out_path = Path(args.out)
        if not out_path.is_absolute():
            out_path = ROOT / out_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(
            json.dumps([result.to_dict() for result in results], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
