import json
from contextlib import contextmanager
from functools import lru_cache

from engine.models import ImportedEvidence
from engine.persistence import DomainError, Refusal

from .history import ImportedStrength, Observation, Snapshot, fixture, reconcile


@lru_cache(maxsize=24)
def initial(scope, p):
    return fixture(scope, p)


class Repository:
    def __init__(self, engine, scope, actor, profile):
        self.store = engine.store
        self.authorize = engine.authorize
        self.engine = engine
        self.scope = scope
        self.actor = actor
        self.profile = profile
        self.key = (*scope, profile)

    @contextmanager
    def transaction(self):
        with self.store.connection(write=True) as db:
            self.authorize(db, self.scope, self.actor)
            yield db

    def append(self, db, run, kind, body):
        db.execute(
            "INSERT INTO investigation_log(tenant,athlete,profile,actor,run,kind,body) VALUES(?,?,?,?,?,?,?)",
            (*self.key, self.actor, run, kind, json.dumps(body, allow_nan=False)),
        )

    def current(self, db):
        seed = db.execute(
            "SELECT body FROM investigation_log WHERE tenant=? AND athlete=? AND profile=? AND kind='seed' LIMIT 1",
            self.key,
        ).fetchone()
        if seed:
            base = Snapshot.model_validate_json(seed[0])
            if (base.tenant, base.athlete, base.profile) != self.key:
                raise DomainError("seed_scope_mismatch")
        else:
            base = initial(self.scope, self.profile)
            self.append(db, "", "seed", base.model_dump())
        rows = {r.id: r for r in base.rows}
        for row in db.execute(
            "SELECT body FROM investigation_log WHERE tenant=? AND athlete=? AND profile=? AND kind='revision' ORDER BY seq",
            self.key,
        ):
            r = Observation.model_validate_json(row[0])
            reconcile(rows[r.id], r)
            rows[r.id] = r
        return Snapshot(**{**base.model_dump(exclude={"rows"}), "rows": tuple(rows.values())})

    def context(self, db, include_imported_strength=False):
        history = self.current(db)
        if not include_imported_strength:
            return history
        row = self.engine.current(db, "evidence", self.scope)
        disputed = db.execute(
            "SELECT disputed FROM evidence_current WHERE tenant=? AND athlete=?", self.scope
        ).fetchone()[0]
        attachment = ImportedStrength(
            evidence=ImportedEvidence.model_validate_json(row["body"]), disputed=bool(disputed)
        )
        return Snapshot.model_validate({**history.model_dump(), "imported_strength": attachment})

    def correct(self, expected, r):
        with self.transaction() as db:
            s = self.current(db)
            prior = next((v for v in s.rows if v.id == r.id), None)
            if not prior:
                raise DomainError("unknown_observation", 404)
            if reconcile(prior, r) == "duplicate":
                return s
            if s.fingerprint != expected:
                raise DomainError("stale_history")
            if prior.key != r.key:
                raise DomainError("immutable_setup")
            self.append(db, "", "revision", r.model_dump())
            return self.current(db)

    def capture(self, run, q, model):
        with self.transaction() as db:
            full = self.context(db, q.include_imported_strength)
            s = full.window(q)
            self.append(
                db,
                run,
                "created",
                dict(
                    id=run,
                    request=q.model_dump(),
                    model=model,
                    fingerprint=full.fingerprint,
                    snapshot=s.model_dump(),
                    window_fingerprint=s.fingerprint,
                    state="CREATED",
                ),
            )
            self.append(db, run, "start", dict(state="INVESTIGATING"))
            return s, full.fingerprint

    def record(self, run, kind, data):
        with self.transaction() as db:
            self.append(db, run, kind, data)

    def finish(self, run, fingerprint, data, include_imported_strength=False):
        with self.store.connection(write=True) as db:
            try:
                self.authorize(db, self.scope, self.actor)
            except Refusal:
                self.append(
                    db, run, "final", dict(state="CANCELLED", reason="authorization_revoked")
                )
                raise
            if self.context(db, include_imported_strength).fingerprint != fingerprint:
                data.update(state="STALE", report=None, reason="history_changed")
            self.append(db, run, "final", data)
        return self.read(run)

    def read(self, run=None, limit=20, offset=0):
        with self.transaction() as db:
            current = self.current(db).fingerprint
            query = " FROM investigation_log WHERE tenant=? AND athlete=? AND profile=?"
            if run is None:
                entries = db.execute(
                    "SELECT run" + query + " AND kind='created' ORDER BY seq DESC LIMIT ? OFFSET ?",
                    (*self.key, limit, offset),
                ).fetchall()
                return [self.detail(db, row[0], query, current, True) for row in entries]
            return self.detail(db, run, query, current, False)

    def detail(self, db, run, query, current, brief):
        report = dict(trace=[], report=None, events=[])
        for row in db.execute(
            "SELECT kind,body,recorded,actor,CAST(strftime('%s','now') AS INTEGER)-CAST(strftime('%s',recorded) AS INTEGER) AS age"
            + query
            + " AND run=? ORDER BY seq",
            (*self.key, run),
        ):
            obj = json.loads(row["body"])
            if not brief:
                report["events"].append(
                    dict(
                        at=row["recorded"],
                        event=row["kind"],
                        actor=row["actor"],
                        state=obj.get("state"),
                    )
                )
            if row["kind"] == "created":
                active = current
                if obj["request"].get("include_imported_strength", False):
                    active = self.context(db, True).fingerprint
                report.update(
                    obj,
                    created=row["recorded"],
                    actor=row["actor"],
                    stale=obj["fingerprint"] != active,
                )
                report["window_fingerprint"] = obj.get("window_fingerprint")
                if brief:
                    report.pop("snapshot")
                age = row["age"]
            elif row["kind"] == "tool":
                if not brief:
                    report["trace"].append(obj)
            else:
                report.update(obj)
        if "id" not in report:
            raise DomainError("run_not_found", 404)
        if report["state"] == "INVESTIGATING" and age > 100:
            report["state"] = "INTERRUPTED"
        if brief:
            report.pop("report")
            report.pop("trace")
        return report
