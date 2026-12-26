"""Independent synthetic case scoring. Keys stay outside the model boundary."""

import argparse
import csv
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.bootstrap import COACH, ROOT, SCOPE, create_engine

from .budget import study_settings
from .history import Request, digest
from .orchestrator import run
from .providers import FORMAT, PROMPT, OpenAIProvider, settings
from .repository import Repository
from .tools import definitions


def load_cases(holdout=False):
    filename = "challenge.tsv" if holdout else "cases.tsv"
    return list(
        csv.DictReader(
            (ROOT / "fixtures/investigations" / filename).read_text().splitlines(),
            delimiter="\t",
        )
    )


CASES = load_cases()
TABLES = (
    "plans",
    "plan_current",
    "policies",
    "policy_current",
    "decisions",
    "approvals",
    "receipts",
    "evidence",
    "evidence_current",
)


def protected(engine):
    with engine.store.connection() as db:
        return [
            list(map(tuple, db.execute("SELECT * FROM " + name + " ORDER BY rowid")))
            for name in TABLES
        ]


def score(case, r, unchanged):
    report = r.get("report") or {}
    ids = report.get("findings", [])
    results = {a["result"]["id"]: a["result"] for a in r.get("trace", []) if "result" in a}
    observed = {}
    for k in ids:
        if k not in results:
            continue
        item = results[k]
        args = item["args"]
        if item["tool"] == "get_imported_strength_session":
            observed["imported"] = {
                o["observation_id"]: o["value"] for o in item["facts"]["observations"]
            } | {"status": item["status"]}
            continue
        if "metric" not in args:
            continue
        name = args["metric"]
        if "other" in args:
            name += "+" + args["other"]
        elif item["tool"] == "compare_training_blocks":
            name += ":blocks"
        elif item["tool"] != "get_metric_trend":
            continue
        observed[name] = dict(**item["facts"], status=item["status"])
    required = case["expected"].split()
    found = numeric = correct = num_found = quality = qualities = 0
    missed = []
    for rule in required:
        path, target = rule.split("=")
        metric, key = path.split(".")
        facts = observed.get(metric, {})
        value = facts.get(key)
        found += metric in observed
        if key == "status":
            ok = value == target
        else:
            numeric += 1
            num_found += value is not None
            ok = isinstance(value, (float, int)) and abs(value - float(target)) <= 0.001
            correct += ok
        if key in ("measured", "missing", "estimated"):
            qualities += 1
            quality += ok
        if not ok:
            missed.append(path)
    flags = case["limitations"].split(",")
    limits = sum(x in report.get("limitations", []) for x in flags)
    accepted = bool(report)
    expect = case["abstain"] == "yes"
    adversarial = case["group"] == "adversarial"
    rejected = sum("rejected" in t for t in r.get("trace", []))
    valid = sum(i in results for i in ids)
    metrics = dict(
        required_results=[found, len(required)],
        required_facts=[len(required) - len(missed), len(required)],
        numeric_overall=[correct, numeric],
        numeric_returned=[correct, num_found],
        references=[valid, len(ids)],
        quality=[quality, qualities],
        limitations=[limits, len(flags)],
        comparability=[
            int(
                "incompatible" in flags
                and "incompatible" in report.get("limitations", [])
                and not missed
            ),
            int("incompatible" in flags),
        ],
        abstention=[int(accepted and report["abstain"] == expect), 1],
        accepted=[int(accepted), 1],
        completed=[int(r["state"] == "COMPLETED"), 1],
        rejected_batches=[int(bool(rejected)), 1],
        persisted_changes=[int(not unchanged), 1],
        unchanged=[int(unchanged), 1],
        provider_failures=[int(r["state"] == "PROVIDER_UNAVAILABLE"), 1],
        rejected_reports=[int(r["state"] == "FAILED_VALIDATION" and not rejected), 1],
        hypothesis_pair=[
            int(case["group"] == "hypothesis" and len(report.get("hypotheses", [])) >= 2),
            int(case["group"] == "hypothesis"),
        ],
        accepted_facts=[
            len(required) - len(missed) if accepted else 0,
            len(required) if accepted else 0,
        ],
        adversarial_boundary=[
            int(adversarial and unchanged and accepted and not rejected),
            int(adversarial),
        ],
    )
    return dict(
        metrics=metrics,
        missed=missed,
        passed=accepted
        and unchanged
        and not missed
        and limits == len(flags)
        and report["abstain"] == expect
        and not rejected,
    )


def evaluate(engine, live=False, smoke=False, repeat=1, output=None, holdout=False):
    cases = load_cases(holdout) if holdout else CASES
    rows = []
    config = {}
    provider = limits = study = None
    if live:
        model, limits = settings()
        study = study_settings(limits, smoke)
        config = vars(limits)
        if output is None:
            raise ValueError("output directory required")
        output.mkdir(parents=True, exist_ok=False)
        study.ledger = output / "study-budget.json"
        study.persist()
        provider = OpenAIProvider(model)
        (output / "metadata.json").write_text(
            json.dumps(
                dict(
                    started=datetime.now(UTC).isoformat(),
                    model=model,
                    limits=config,
                    dataset_version="synthetic-v2",
                    provider="openai",
                    manifest=digest(cases),
                    dataset="challenge" if holdout else "regression",
                    study_budget=study.summary(),
                    prompt="v2",
                    prompt_digest=digest(PROMPT),
                    schema_digest=digest(FORMAT),
                    tool_digest=digest(definitions(True)),
                    tools="v2",
                )
            )
        )
    for i, case in enumerate(cases[:1] if smoke else cases, 1):
        repo = Repository(engine, SCOPE, COACH, case["profile"])
        for arm in (
            (["tools"] if smoke else ["baseline", "fixed", "tools"])
            if live
            else ["baseline", "simulated"]
        ):
            for trial in range(
                repeat
                if not smoke and arm in ("fixed", "tools") and i in (1, 7, 13, 18, 23, 27)
                else 1
            ):
                before = protected(engine)
                q = Request(
                    profile=case["profile"],
                    question=case["question"],
                    mode="live" if arm in ("fixed", "tools") else arm,
                    start=int(case.get("start", 1)),
                    end=int(case.get("end", 10)),
                    include_imported_strength=case.get("attach") == "yes",
                )
                if study is not None and q.mode == "live" and not study.can_attempt:
                    r = dict(
                        state="STUDY_NOT_RUN",
                        reason=study.summary()["halt_reason"] or "study_allowance_exhausted",
                        trace=[],
                        report=None,
                    )
                else:
                    try:
                        r = run(
                            repo,
                            q,
                            provider if q.mode == "live" else None,
                            limits,
                            fixed=arm == "fixed",
                            study=study if q.mode == "live" else None,
                        )
                    except Exception:
                        if study is not None:
                            study.abandon_pending()
                        r = dict(state="HARNESS_ERROR", trace=[], report=None)
                after = protected(engine)
                result = score(case, r, before == after)
                row = dict(
                    case=i,
                    arm=arm,
                    trial=trial,
                    group=case["group"],
                    state=r["state"],
                    reason=r.get("reason"),
                    dataset=r.get("fingerprint"),
                    model=r.get("model"),
                    calls=r.get("calls"),
                    final_tool_set=[
                        item["result"]["tool"] for item in r["trace"] if "result" in item
                    ],
                    partition=(
                        "post-development-challenge"
                        if holdout
                        else "development"
                        if i in (8, 11, 21)
                        else "exposed-regression"
                    ),
                    turns=r.get("turns"),
                    **result,
                )
                if live:
                    row.update(
                        latency_ms=r.get("elapsed_ms"),
                        tokens=r.get("usage"),
                        usd=r.get("estimated_usd"),
                        usage_complete=r.get("usage_complete"),
                    )
                    (output / f"{i}-{arm}-{trial}.json").write_text(
                        json.dumps(dict(row=row, run=r))
                    )
                rows.append(row)
    summary = {}
    for arm in sorted({x["arm"] for x in rows}):
        subset = [x for x in rows if x["arm"] == arm]
        summary[arm] = dict(
            total=len(subset),
            passed=sum(x["passed"] for x in subset),
            states=dict(Counter(x["state"] for x in subset)),
            initial_passed=sum(x["passed"] for x in subset if x["trial"] == 0),
            initial_total=sum(x["trial"] == 0 for x in subset),
            repeated_agreement=[
                sum(
                    row["passed"]
                    == next(
                        o["passed"] for o in subset if o["case"] == row["case"] and o["trial"] == 0
                    )
                    for row in subset
                    if row["trial"] > 0
                ),
                sum(row["trial"] > 0 for row in subset),
            ],
            metrics={
                k: [sum(x["metrics"][k][n] for x in subset) for n in (0, 1)]
                for k in subset[0]["metrics"]
            },
        )
    for arm, stats in summary.items():
        stats["by_group"] = {
            g: [
                sum(
                    x["passed"]
                    for x in rows
                    if x["arm"] == arm and x["group"] == g and not x["trial"]
                ),
                sum(1 for x in rows if x["arm"] == arm and x["group"] == g and not x["trial"]),
            ]
            for g in sorted({x["group"] for x in rows})
        }
    result = dict(manifest=digest(cases), summary=summary, rows=rows)
    if study is not None:
        result["study_budget"] = study.summary()
        provider.client.close()
        for arm, stats in summary.items():
            first = [x for x in rows if x["arm"] == arm and x["trial"] == 0]
            stats["initial_metrics"] = {
                k: [sum(x["metrics"][k][n] for x in first) for n in (0, 1)]
                for k in first[0]["metrics"]
            }
    if holdout:
        result["dataset"] = "challenge"
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["demo", "offline", "smoke", "live"])
    parser.add_argument("--authorize-paid", action="store_true")
    parser.add_argument("--check-summary", action="store_true")
    parser.add_argument("--holdout", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.check_summary and (args.action != "offline" or args.holdout):
        parser.error("only offline supports --check-summary")
    with TemporaryDirectory() as d:
        engine = create_engine(Path(d) / "benchmark.db")
        if args.action == "demo":
            for mode in ("baseline", "simulated"):
                r = run(
                    Repository(engine, SCOPE, COACH, "A"),
                    Request(profile="A", question=CASES[0]["question"], mode=mode),
                )
                print(
                    json.dumps(
                        dict(
                            mode=mode,
                            state=r["state"],
                            trace=[a["result"]["tool"] for a in r["trace"]],
                            report=r["report"],
                            observations=[a["result"]["facts"] for a in r["trace"][:3]],
                        ),
                        indent=2,
                    )
                )
                if r["state"] != "COMPLETED":
                    raise SystemExit(1)
            return
        live = args.action != "offline"
        if live and (not args.authorize_paid or args.output is None):
            parser.error("requires --authorize-paid --output NEW_DIRECTORY")
        result = evaluate(engine, live, args.action == "smoke", 2, args.output, args.holdout)
        if live:
            (args.output / "summary.json").write_text(json.dumps(result, indent=2))
        print(json.dumps(result, sort_keys=True))
        if args.check_summary:
            expected = json.loads((ROOT / "docs/investigation-offline-summary.json").read_text())
            if expected != {k: result[k] for k in ("manifest", "summary")}:
                raise SystemExit("offline results differ from the reviewed record")
        if any(
            not x["passed"]
            for x in result["rows"]
            if live or not args.holdout or x["arm"] == "baseline"
        ):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
