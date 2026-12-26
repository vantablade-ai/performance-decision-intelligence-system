import hashlib
import json
from datetime import date, timedelta
from functools import cached_property
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.models import ID, ImportedEvidence
from engine.persistence import DomainError

UNITS = dict(
    squat="kg",
    rdl="kg",
    velocity="m/s",
    cmj="cm",
    broad="cm",
    contact="s",
    jump="m",
    sprint10="s",
    fly30="s",
    sessions="sessions",
    volume="kg·reps",
    intensity="%1RM",
    contacts="contacts",
    sprints="m",
    duration="min",
    rpe="CR10",
    rsi="m/s",
    internal="AU",
)
EXPOSURE = ("sessions", "volume", "intensity", "contacts", "sprints", "internal")
PROFILES = dict(
    A="Strength divergence",
    B="Balanced development",
    C="Protocol change",
    D="Incomplete log",
    E="Mixed jumps",
    F="Correction exercise",
    G="Strength priority",
    H="Strength plateau and rebound improvement",
    I="Mixed changes and incomplete testing",
    J="Mid-block equipment and environment change",
)
OBJECTIVE = "Improve reactive jumping for court play"


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False, strict=True)


class Observation(Contract):
    id: ID
    revision: int = Field(ge=1)
    week: int = Field(ge=1, le=10)
    metric: ID
    value: float | None = Field(ge=0, le=1000000)
    quality: Literal["measured", "estimated", "missing", "invalidated"]
    protocol: ID
    device: ID
    conditions: ID
    load: float | None = Field(ge=0, le=2000)
    reps: int | None = Field(ge=1, le=20)
    source: Literal["local-synthetic-v2"] = "local-synthetic-v2"

    @property
    def timestamp(self):
        return day(self.week) + "T12:00:00Z"

    @property
    def event(self):
        return f"w{self.week}." + (
            "drop"
            if self.metric in ("jump", "contact")
            else "representative"
            if self.metric in ("duration", "rpe")
            else self.metric
        )

    @property
    def block(self):
        return "I" if self.week <= 5 else "II"

    @model_validator(mode="after")
    def check(self):
        if (
            self.metric not in UNITS
            or self.metric in ("rsi", "internal")
            or self.id != f"w{self.week}.{self.metric}"
        ):
            raise ValueError("identity")
        if (self.value is None) != (self.quality in ("missing", "invalidated")):
            raise ValueError("quality")
        if self.value is not None:
            if (
                self.metric == "rpe"
                and self.value > 10
                or self.metric == "intensity"
                and self.value > 100
            ):
                raise ValueError("scale")
            if self.metric in ("sessions", "contacts") and not float(self.value).is_integer():
                raise ValueError("count")
            if self.metric not in (*EXPOSURE, "rpe", "duration") and self.value < 0.001:
                raise ValueError("positive test")
        if self.metric in ("jump", "contact") and self.value is not None and self.value > 5:
            raise ValueError("check metres or seconds")
        if self.metric == "velocity" and self.load is None:
            raise ValueError("load")
        if self.metric in ("squat", "rdl") and self.reps != 1:
            raise ValueError("single")
        return self

    @property
    def key(self):
        return self.device, self.protocol, self.conditions, self.load, self.reps


class Request(Contract):
    profile: Literal["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"]
    start: int = Field(default=1, ge=1, le=10)
    end: int = Field(default=10, ge=1, le=10)
    question: str = Field(min_length=3, max_length=320, pattern=r"^[^\x00-\x1f]+$")
    mode: Literal["baseline", "simulated", "live"] = "baseline"
    include_imported_strength: bool = False

    @model_validator(mode="after")
    def period(self):
        if self.start >= self.end or len(self.question.strip()) < 3:
            raise ValueError("period or question")
        return self


class ImportedStrength(Contract):
    """A distinct dated, versioned session from the existing evidence store."""

    evidence: ImportedEvidence
    disputed: bool


class Snapshot(Contract):
    tenant: ID
    athlete: ID
    profile: ID
    objective: str
    rows: tuple[Observation, ...]
    note: str = Field(max_length=200)
    imported_strength: ImportedStrength | None = None

    @model_validator(mode="after")
    def scheduled_grid(self):
        if self.imported_strength is not None:
            e = self.imported_strength.evidence
            if (e.summary.tenant, e.summary.athlete) != (self.tenant, self.athlete):
                raise ValueError("imported strength scope")
        keys = {(row.week, row.metric) for row in self.rows}
        if self.profile not in PROFILES or len(self.rows) != len(keys) or not keys:
            raise ValueError("unknown profile, duplicate or empty schedule")
        weeks = {row.week for row in self.rows}
        if weeks != set(range(min(weeks), max(weeks) + 1)) or keys != {
            (week, metric)
            for week in weeks
            for metric in UNITS
            if metric not in ("rsi", "internal")
        }:
            raise ValueError("use explicit missing slots")
        return self

    @cached_property
    def fingerprint(self):
        # Preserve identities of pre-attachment snapshots and regression fixtures.
        excluded = {"imported_strength"} if self.imported_strength is None else set()
        return digest(self.model_dump(exclude=excluded))

    @cached_property
    def weeks(self):
        return sorted({r.week for r in self.rows})

    def window(self, q):
        if self.profile != q.profile:
            raise DomainError("profile_mismatch", 409)
        data = self.model_dump(exclude={"rows"})
        if not q.start <= 6 <= q.end:
            data["note"] = "No block change recorded in this interval. No recovery log."
        return Snapshot(
            **data,
            rows=tuple(r for r in self.rows if q.start <= r.week <= q.end),
        )


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, allow_nan=False).encode()).hexdigest()


def day(w):
    return (date(2026, 8, 3) + timedelta(weeks=w - 1)).isoformat()


def fixture(scope, p):
    if p not in PROFILES:
        raise DomainError("unknown_profile", 404)
    rows = []
    for i in range(10):
        t = i / 9
        balanced = p == "B"
        values = dict(
            squat=100 + 12 * t,
            rdl=120 + 9 * t,
            velocity=0.6 + 0.06 * t,
            cmj=50 + (3 if balanced else -1) * t,
            broad=240 + (10 if p in "BE" else -4) * t,
            contact=0.2,
            jump=0.4 + (0.04 if balanced else -0.04) * t,
            sprint10=1.9 - 0.03 * t,
            fly30=3.3 + (0.1 if p == "E" else -0.06) * t,
            sessions=3 + int(i >= 5),
            volume=5000 + 200 * i,
            intensity=72 + i,
            contacts=40 if balanced or i < 5 else 20,
            sprints=180 + 10 * i,
            duration=60 + i,
            rpe=6 + int(i >= 5),
        )
        if p == "E":
            values.update(cmj=50 + 4 * t, velocity=0.6 - 0.09 * t)
        if p == "H":
            values.update(
                squat=120 + 2 * min(i, 4),
                cmj=48 + 0.5 * i,
                jump=0.36 if i < 5 else 0.42,
                contacts=30 if i < 5 else 50,
                volume=6000 if i < 5 else 5000,
                velocity=0.65 + 0.01 * i,
                sprint10=1.85 - 0.01 * i,
                fly30=3.2 - 0.02 * i,
            )
        if p == "I":
            values.update(
                squat=140 + i,
                cmj=55 - 0.25 * i,
                jump=0.44,
                contact=0.20 + 0.005 * i,
                contacts=35,
                velocity=0.72 - 0.01 * i,
                broad=250 + i,
                sprints=200,
                duration=45 + i,
                rpe=5 if i < 5 else 7,
            )
        if p == "J":
            values.update(
                squat=110 + i, cmj=51 + 0.5 * i, jump=0.38 + 0.002 * i, velocity=0.62 + 0.005 * i
            )
        for metric, v in values.items():
            quality = "measured"
            if p == "D":
                if metric in ("contacts", "jump") or metric in ("cmj", "duration") and i >= 4:
                    quality, v = "missing", None
                elif metric in ("squat", "rdl"):
                    quality = "estimated"
            if p == "I":
                if metric == "squat" and i == 0:
                    quality = "estimated"
                elif (metric, i) in (("cmj", 3), ("jump", 7)):
                    quality, v = "missing", None
            changed = p == "C" and i >= 5
            changed_velocity = p == "J" and i >= 5 and metric == "velocity"
            protocol = {
                "squat": "squat-1RM",
                "rdl": "rdl-1RM",
                "velocity": "squat-mean-concentric",
                "cmj": "hands-on-hips",
                "jump": "drop30cm",
                "contact": "drop30cm",
                "sprint10": "standing-gates10",
                "fly30": "runin20-gates30",
                "rpe": "representative-session",
                "duration": "representative-session",
            }.get(metric, metric)
            device = "log" if metric in (*EXPOSURE, "duration", "rpe") else "stationA"
            if (changed and metric in ("velocity", "cmj")) or changed_velocity:
                device = "stationB"
            rows.append(
                Observation(
                    id=f"w{i + 1}.{metric}",
                    revision=1,
                    week=i + 1,
                    metric=metric,
                    value=round(v, 5) if v is not None else None,
                    quality=quality,
                    protocol="alternate-drop"
                    if changed and metric in ("jump", "contact")
                    else protocol,
                    device=device,
                    conditions="outdoor"
                    if (changed and metric in ("fly30", "sprint10"))
                    or (p == "J" and i >= 5 and metric == "fly30")
                    else "indoor",
                    load=(90 if changed or changed_velocity else 80)
                    if metric == "velocity"
                    else None,
                    reps=1 if metric in ("squat", "rdl") else None,
                )
            )
    return Snapshot(
        tenant=scope[0],
        athlete=scope[1],
        profile=p,
        objective=(
            "Prioritize squat maximum"
            if p == "G"
            else "Prioritize acceleration while maintaining maximal strength"
            if p == "J"
            else OBJECTIVE
        ),
        rows=tuple(rows),
        note="Intervention in transition to second block: added weekly resistance session in block II. No recovery log.",
    )


def reconcile(old, new):
    if old is None:
        return "new"
    if (old.id, old.source, old.week) != (new.id, new.source, new.week):
        raise DomainError("wrong_source")
    if new == old:
        return "duplicate"
    if new.revision <= old.revision:
        raise DomainError("older" if new.revision < old.revision else "conflict")
    if new.revision != old.revision + 1:
        raise DomainError("revision_gap")
    return "correction"
