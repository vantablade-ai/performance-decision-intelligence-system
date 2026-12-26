import os
from threading import Lock

from fastapi import Query
from pydantic import BaseModel, Field

from engine.persistence import DomainError

from .history import PROFILES, UNITS, Contract, Observation, Request, day
from .orchestrator import run
from .providers import OpenAIProvider, settings
from .repository import Repository
from .tools import Result, analyze
from .validation import Report

QUESTIONS = [
    "Why might strength and jumping diverge?",
    "Compare training blocks and exposures.",
    "Which tests are comparable?",
    "What evidence is missing?",
    "Which variables move together?",
    "Which alternative explanations fit?",
    "What matters for this objective?",
]


class Correction(Contract):
    expected: str = Field(pattern="^[a-f0-9]{64}$")
    observation: Observation


class History(BaseModel):
    tenant: str
    athlete: str
    profile: str
    objective: str
    note: str
    rows: list[Observation]
    profiles: dict[str, str]
    units: dict[str, str]
    dates: dict[int, str]
    weeks: list[int]
    questions: list[str]
    fingerprint: str
    trends: dict[str, Result]
    live: str | None
    imported_strength: dict | None = None


class Revision(BaseModel):
    actor: str
    recorded: str
    observation: Observation


class Fingerprint(BaseModel):
    fingerprint: str


class Entry(BaseModel):
    id: str
    created: str
    actor: str
    request: Request
    model: str
    fingerprint: str
    window_fingerprint: str | None = None
    state: str
    stale: bool
    turns: int = 0
    calls: int = 0
    reason: str | None = None
    usage: dict[str, int] | None = None
    metered_turns: int = 0
    usage_complete: bool | None = None
    estimated_usd: float | None = None
    price_basis: dict[str, float] | None = None
    elapsed_ms: int | None = None
    access: str | None = None
    prompt: str | None = None
    tool_version: str | None = None


class Detail(Entry):
    snapshot: dict
    events: list[dict]
    trace: list[dict]
    report: Report | None


def register(app, prefix, Actor, ID, engine):
    lock = Lock()
    spent = False

    def repo(tenant, athlete, actor, profile):
        return Repository(engine(), (tenant, athlete), actor, profile)

    def enabled():
        try:
            model, _ = settings()
            if os.getenv("PDIE_INVESTIGATION_WEB") == "one-run" and not spent:
                return model
        except ValueError:
            pass
        return None

    @app.get(prefix + "/history/imported-strength", response_model=dict)
    def strength(tenant: ID, athlete: ID, actor: Actor):
        evidence = engine().read((tenant, athlete), actor, "evidence")
        return dict(
            source=evidence.source_repository,
            commit=evidence.source_commit,
            version=evidence.import_version,
            session=evidence.summary.session,
            observations=[v.model_dump() for v in evidence.views],
        )

    @app.get(prefix + "/history", response_model=History)
    def history(
        tenant: ID, athlete: ID, actor: Actor, profile: str = "A", start: int = 1, end: int = 10
    ):
        r = repo(tenant, athlete, actor, profile)
        with r.transaction() as db:
            if not 1 <= start < end <= 10:
                raise DomainError("period", 422)
            full = r.current(db)
            attached = r.context(db, True)
        s = full.window(Request(profile=profile, start=start, end=end, question=QUESTIONS[0]))
        return dict(
            **s.model_dump(exclude={"note", "imported_strength"}),
            note=s.note if 6 in s.weeks else "No intervention recorded within this period.",
            profiles=PROFILES,
            units=UNITS,
            dates={w: day(w) for w in s.weeks},
            weeks=s.weeks,
            questions=QUESTIONS,
            fingerprint=full.fingerprint,
            trends={m: analyze(s, "get_metric_trend", dict(metric=m)) for m in UNITS},
            live=enabled() if actor == "coach" else None,
            imported_strength=analyze(attached, "get_imported_strength_session", {}).model_dump(),
        )

    @app.post(prefix + "/history/revisions", response_model=Fingerprint)
    def revise(tenant: ID, athlete: ID, actor: Actor, profile: str, body: Correction):
        s = repo(tenant, athlete, actor, profile).correct(body.expected, body.observation)
        return dict(fingerprint=s.fingerprint)

    @app.post(prefix + "/investigations", response_model=Detail, status_code=201)
    def investigate(tenant: ID, athlete: ID, actor: Actor, body: Request):
        nonlocal spent
        r = repo(tenant, athlete, actor, body.profile)
        if body.mode != "live":
            return run(r, body)
        with r.transaction() as db:
            r.current(db)
        with lock:
            if not enabled() or actor != "coach" or body.question not in QUESTIONS:
                raise DomainError("live_disabled_or_custom_question", 403)
            model, limits = settings()
            spent = True
        try:
            provider = OpenAIProvider(model)
        except Exception:
            raise DomainError("live_sdk_unavailable", 503) from None
        try:
            return run(r, body, provider, limits)
        finally:
            provider.client.close()

    @app.get(prefix + "/investigations", response_model=list[Entry])
    def investigations(
        tenant: ID,
        athlete: ID,
        actor: Actor,
        profile: str = "A",
        limit: int = Query(20, ge=1, le=50),
        offset: int = Query(0, ge=0, le=10000),
    ):
        return repo(tenant, athlete, actor, profile).read(limit=limit, offset=offset)

    @app.get(prefix + "/history/revisions", response_model=list[Revision])
    def revisions(
        tenant: ID,
        athlete: ID,
        actor: Actor,
        profile: str = "A",
        limit: int = Query(20, ge=1, le=50),
        offset: int = Query(0, ge=0, le=10000),
    ):
        r = repo(tenant, athlete, actor, profile)
        with r.transaction() as db:
            r.current(db)
            entries = db.execute(
                "SELECT actor,recorded,body FROM investigation_log WHERE tenant=? AND athlete=? AND profile=? AND kind='revision' ORDER BY seq DESC LIMIT ? OFFSET ?",
                (*r.key, limit, offset),
            )
            return [
                dict(
                    actor=x["actor"],
                    recorded=x["recorded"],
                    observation=Observation.model_validate_json(x["body"]),
                )
                for x in entries
            ]

    @app.get(prefix + "/investigations/{run_id}", response_model=Detail)
    def detail(tenant: ID, athlete: ID, actor: Actor, run_id: ID, profile: str = "A"):
        return repo(tenant, athlete, actor, profile).read(run_id)
