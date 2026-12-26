import json

import pytest

from engine.bootstrap import COACH, SCOPE, load_evidence
from engine.investigation.budget import StudyBudget, study_settings
from engine.investigation.history import Request
from engine.investigation.orchestrator import run
from engine.investigation.providers import Limits, Stop, Turn
from engine.investigation.repository import Repository
from engine.investigation.tools import analyze, definitions
from engine.investigation.validation import validate


def test_study_request_cap():
    limits = Limits(input_rate=10, output_rate=20)
    study = StudyBudget(1.0, 2)
    for _ in range(2):
        study.reserve(limits, 1000, 100)
        study.settle(limits, {"input_tokens": 500, "output_tokens": 50})
    assert study.summary()["attempted_requests"] == 2
    assert study.summary()["metered_estimated_usd"] == pytest.approx(0.012)
    with pytest.raises(Stop, match="STUDY_BUDGET_EXHAUSTED"):
        study.reserve(limits, 1000, 100)


def test_cumulative_budget_and_unknown_charge():
    limits = Limits(input_rate=10, output_rate=20)
    study = StudyBudget(0.02, 10)
    study.reserve(limits, 1000, 100)
    study.settle(limits, {"input_tokens": 900, "output_tokens": 100})
    with pytest.raises(Stop):
        study.reserve(limits, 1000, 100)
    assert study.attempts == 1
    other = StudyBudget(1, 10)
    other.reserve(limits, 1000, 100)
    other.abandon_pending()
    assert not other.can_attempt
    assert other.summary()["unresolved_reserved_usd"] == pytest.approx(0.012)
    assert not other.summary()["usage_complete"]


def test_actual_usage_exceeds_reservation():
    limits = Limits(input_rate=10, output_rate=20)
    study = StudyBudget(1, 10)
    study.reserve(limits, 100, 100)
    with pytest.raises(Stop):
        study.settle(limits, {"input_tokens": 500, "output_tokens": 100})
    assert study.summary()["metered_requests"] == 1
    assert not study.can_attempt


def test_study_requires_explicit_total_limits(monkeypatch):
    monkeypatch.delenv("PDIE_INVESTIGATION_STUDY_BUDGET_USD", raising=False)
    monkeypatch.delenv("PDIE_INVESTIGATION_STUDY_MAX_REQUESTS", raising=False)
    with pytest.raises(ValueError):
        study_settings(Limits(budget=0.1))
    assert study_settings(Limits(budget=0.1), smoke=True).max_requests == 6


def test_run_uses_same_study_guard_across_investigations(engine):
    class Provider:
        model = "test"

        def respond(self, messages, tools, cap, timeout):
            return Turn(error="REFUSAL", usage={"input_tokens": 100, "output_tokens": 20})

    repo = Repository(engine, SCOPE, COACH, "A")
    request = Request(profile="A", question="Compare measured tests", mode="live")
    limits = Limits(input_rate=1, output_rate=2, budget=1)
    study = StudyBudget(1, 1)
    first = run(repo, request, Provider(), limits, study=study)
    second = run(repo, request, Provider(), limits, study=study)
    assert first["reason"] == "REFUSAL"
    assert second["state"] == "STUDY_BUDGET_EXHAUSTED"
    assert study.attempts == 1


def test_imported_evidence_is_separate_and_version_bound(engine):
    repo = Repository(engine, SCOPE, COACH, "A")
    request = Request(profile="A", question="Inspect measured evidence", mode="baseline")
    attached = request.model_copy(update={"include_imported_strength": True})
    ordinary = run(repo, request)
    result = run(repo, attached)
    assert result["state"] == "COMPLETED"
    assert result["fingerprint"] != ordinary["fingerprint"]
    with repo.transaction() as db:
        s = repo.context(db, True)
        plain = repo.current(db)
    assert s.rows == plain.rows
    tool = analyze(s, "get_imported_strength_session", {})
    assert tool.facts["source"]["import_version"] == 1
    assert any(o["value"] == 2400 for o in tool.facts["observations"])
    assert any(r.startswith("imported:m:") for r in tool.refs)
    assert "get_imported_strength_session" not in {d["name"] for d in definitions()}
    assert "get_imported_strength_session" in {d["name"] for d in definitions(True)}
    with pytest.raises(ValueError):
        analyze(plain, "get_imported_strength_session", {})
    engine.import_evidence(SCOPE, COACH, load_evidence("corrected"))
    assert repo.read(result["id"])["stale"]
    assert not repo.read(ordinary["id"])["stale"]
    old = repo.read(result["id"])
    assert old["report"]
    assert old["snapshot"]["imported_strength"]["evidence"]["import_version"] == 1
    fresh = run(repo, attached)
    assert not fresh["stale"]
    assert any(
        o["value"] == 2200
        for t in fresh["trace"]
        if t["result"]["tool"] == "get_imported_strength_session"
        for o in t["result"]["facts"]["observations"]
    )


def test_hypothesis_cannot_assert_causality_or_use_unavailable_support(engine):
    repo = Repository(engine, SCOPE, COACH, "A")
    result = run(repo, Request(profile="A", question="Investigate trends", mode="simulated"))
    with repo.transaction() as db:
        s = repo.current(db)
    results = [analyze(s, t["result"]["tool"], t["result"]["args"]) for t in result["trace"]]
    report = result["report"]
    assert report["hypotheses"]
    for phrase in (
        "Fatigue is responsible for rebound decline.",
        "Rebound decline is due to fatigue.",
    ):
        candidate = {**report, "hypotheses": [{**report["hypotheses"][0], "possibility": phrase}]}
        with pytest.raises(ValueError):
            validate(json.dumps(candidate), s, results)


def test_new_challenge_is_separate_and_baseline_passes(engine):
    from engine.investigation.evaluation import CASES, evaluate, load_cases

    challenge = load_cases(True)
    assert len(challenge) == 12
    assert {c["profile"] for c in challenge} == {"H", "I", "J"}
    assert not {c["question"] for c in CASES} & {c["question"] for c in challenge}
    result = evaluate(engine, holdout=True)
    assert result["summary"]["baseline"]["passed"] == 12
    assert result["summary"]["simulated"]["total"] == 12


def test_budget_ledger_records_pending_and_unmetered_requests(tmp_path):
    limits = Limits(input_rate=10, output_rate=20)
    study = StudyBudget(1, 10, ledger=tmp_path / "study-budget.json")
    study.reserve(limits, 1000, 100)
    pending = json.loads(study.ledger.read_text())
    assert pending["attempted_requests"] == 1
    assert pending["pending_reserved_usd"] == pytest.approx(0.012)
    study.abandon_pending()
    stopped = json.loads(study.ledger.read_text())
    assert stopped["pending_reserved_usd"] == 0
    assert stopped["unresolved_reserved_usd"] == pytest.approx(0.012)
    assert stopped["halt_reason"] == "unmetered_request_requires_reconciliation"


def test_full_study_preserves_skipped_cases_and_budget_ledger(engine, monkeypatch, tmp_path):
    from engine.investigation import evaluation

    class FakeClient:
        def close(self):
            pass

    class Provider:
        model = "test"
        client = FakeClient()

        def respond(self, messages, tools, cap, timeout):
            return Turn(error="MISSING_USAGE")

    monkeypatch.setattr(evaluation, "CASES", evaluation.CASES[:2])
    monkeypatch.setattr(
        evaluation, "settings", lambda: ("test", Limits(input_rate=1, output_rate=2, budget=1))
    )
    monkeypatch.setattr(evaluation, "OpenAIProvider", lambda model: Provider())
    monkeypatch.setenv("PDIE_INVESTIGATION_STUDY_BUDGET_USD", "1")
    monkeypatch.setenv("PDIE_INVESTIGATION_STUDY_MAX_REQUESTS", "6")
    output = tmp_path / "evaluation"
    report = evaluation.evaluate(engine, live=True, output=output)
    assert len(report["rows"]) == 6
    assert report["study_budget"]["attempted_requests"] == 1
    assert not report["study_budget"]["usage_complete"]
    assert sum(row["state"] == "STUDY_NOT_RUN" for row in report["rows"]) == 3
    assert report["summary"]["baseline"]["passed"] == 2
    assert json.loads((output / "study-budget.json").read_text()) == report["study_budget"]


def test_incompatible_result_is_not_hypothesis_support(engine):
    repo = Repository(engine, SCOPE, COACH, "J")
    result = run(repo, Request(profile="J", question="Compare measured tests"))
    with repo.transaction() as db:
        snapshot = repo.current(db)
    results = [analyze(snapshot, t["result"]["tool"], t["result"]["args"]) for t in result["trace"]]
    available = next(x for x in results if x.args.get("metric") == "squat")
    incompatible = next(x for x in results if x.args.get("metric") == "velocity")
    assert incompatible.status == "incompatible"
    hypothesis = dict(
        possibility="A change in measurement conditions might matter.",
        support=[available.id, incompatible.id],
        against=[],
    )
    report = {**result["report"], "hypotheses": [hypothesis]}
    with pytest.raises(ValueError, match="unusable support"):
        validate(json.dumps(report), snapshot, results)
