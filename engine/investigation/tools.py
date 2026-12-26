from statistics import correlation, linear_regression, mean, median, stdev
from typing import Literal

from engine.analytics import analyze as strength_analytics

from .history import EXPOSURE, UNITS, Contract, day, digest

Metric = Literal[tuple(UNITS)]


class Single(Contract):
    metric: Metric


class Pair(Single):
    other: Metric


class Empty(Contract):
    pass


TOOLS = {
    "get_athlete_context": (Empty, "Objective and dates for this snapshot"),
    "get_metric_trend": (
        Single,
        "Measured endpoint change, variability and linear slope per week, matched tests only",
    ),
    "compare_training_blocks": (Single, "Compare measured means before and after week five"),
    "get_training_exposure": (
        Empty,
        "Separate weekly totals and representative session internal load",
    ),
    "analyze_metric_relationship": (
        Pair,
        "Pearson r on at least five same-week measured pairs, descriptive only",
    ),
    "get_measurement_quality": (Empty, "Scheduled coverage, estimated, missing and protocol flags"),
    "get_testing_history": (Single, "Weekly readings with quality and test setup"),
    "get_intervention_history": (Empty, "Recorded block changes and limitations"),
    "get_imported_strength_session": (
        Empty,
        "Separate dated strength export, measured set observations and source provenance; never pool with weekly tests",
    ),
}


def definitions(include_imported_strength=False):
    return [
        dict(type="function", name=k, description=d, strict=True, parameters=m.model_json_schema())
        for k, (m, d) in TOOLS.items()
        if include_imported_strength or k != "get_imported_strength_session"
    ]


class Result(Contract):
    id: str
    tool: str
    args: dict[str, str]
    refs: list[str]
    method: str
    status: Literal["available", "insufficient", "incompatible", "constant"]
    facts: dict[str, str | int | float | list | dict]
    limitations: list[str]


def series(s, m):
    rows = {(r.week, r.metric): r for r in s.rows}
    inputs = {"rsi": ("jump", "contact"), "internal": ("duration", "rpe")}.get(m, (m,))
    data = {}
    keys = set()
    refs = []
    history = []
    counts = dict(missing=0, estimated=0, measured=0)
    for w in s.weeks:
        group = [rows[w, k] for k in inputs]
        refs.extend(f"{r.id}@{r.revision}" for r in group)
        quality = "measured"
        if any(r.value is None for r in group):
            quality = "missing"
        elif any(r.quality == "estimated" for r in group):
            quality = "estimated"
        counts[quality] += 1
        value = None
        if quality == "measured":
            if len(group) > 1 and (
                group[0].event != group[1].event or group[0].protocol != group[1].protocol
            ):
                raise ValueError("mismatched pair")
            keys.add(tuple(r.key for r in group))
            value = group[0].value
            if m == "rsi":
                value /= group[1].value
            if m == "internal":
                value *= group[1].value
            data[w] = value
        history.append(
            [
                w,
                value if len(inputs) > 1 else group[0].value,
                quality,
                group[0].device,
                group[0].protocol,
                group[0].conditions,
                group[0].load,
            ]
        )
    limits = [k for k in ("missing", "estimated") if counts[k]]
    if len(keys) > 1:
        limits.append("incompatible")
    return data, refs, limits, dict(unit=UNITS[m], scheduled=len(history), **counts), history


def analyze(s, name, args):
    schema, method = TOOLS[name]
    params = schema.model_validate(args).model_dump()
    refs = []
    limits = []
    facts = {}
    status = "available"

    def collect(m):
        data, ids, flags, coverage, history = series(s, m)
        refs.extend(ids)
        limits.extend(flags)
        return data, coverage, history

    if name == "get_imported_strength_session":
        if s.imported_strength is None:
            raise ValueError("attachment not authorized")
        attachment = s.imported_strength
        e = attachment.evidence
        analysis = strength_analytics(e)
        source = dict(
            repository=e.source_repository,
            commit=e.source_commit,
            import_version=e.import_version,
            date=e.context.session_date,
            exercise=e.context.exercise,
            session=e.summary.session,
            disputed=attachment.disputed,
        )
        facts = dict(
            source=source,
            scope="Separate dated session; not a weekly test or longitudinal comparison.",
            observations=[],
            missing=analysis.missing,
        )
        if attachment.disputed:
            status = "insufficient"
        else:
            facts["observations"] = [
                o.model_dump() for o in analysis.observations if o.value is not None
            ]
        refs.extend("imported:" + ref for ref in analysis.evidence_ids)
        if analysis.missing:
            limits.append("missing")
        if not analysis.comparable:
            limits.append("incompatible")
    elif name == "get_athlete_context":
        facts = dict(objective=s.objective, period=[day(s.weeks[0]), day(s.weeks[-1])])
    elif name == "get_intervention_history":
        facts = dict(record=s.note if 6 in s.weeks else "No intervention in period")
    elif name in ("get_measurement_quality", "get_training_exposure"):
        for m in EXPOSURE if name == "get_training_exposure" else UNITS:
            data, cov, _ = collect(m)
            facts[m] = cov
            if data and name == "get_training_exposure" and "incompatible" not in series(s, m)[2]:
                cov.update(
                    mean=mean(data.values()),
                    first=next(iter(data.values())),
                    last=list(data.values())[-1],
                )
                if m != "intensity":
                    cov["observed_sum"] = sum(data.values())
            if name == "get_measurement_quality":
                cov["comparable"] = "incompatible" not in series(s, m)[2]
    else:
        m = params["metric"]
        x, facts, history = collect(m)
        weeks = sorted(x)
        if name == "get_testing_history":
            facts["week_value_quality_device_protocol_conditions_load"] = history
        elif "incompatible" in limits and name != "analyze_metric_relationship":
            status = "incompatible"
        elif name == "analyze_metric_relationship":
            other = params["other"]
            if m == other:
                raise ValueError("distinct metrics")
            y, coverage, _ = collect(other)
            pairs = sorted(x.keys() & y.keys())
            facts.update(pairs=pairs, n=len(pairs), other_unit=coverage["unit"])
            a, b = [x[i] for i in pairs], [y[i] for i in pairs]
            if "incompatible" in limits:
                status = "incompatible"
            elif len(pairs) < 5:
                status = "insufficient"
            elif min(len(set(a)), len(set(b))) < 2:
                status = "constant"
            else:
                facts["pearson_r"] = round(correlation(a, b), 6)
        elif name == "compare_training_blocks":
            a = [x[i] for i in weeks if i <= 5]
            b = [x[i] for i in weeks if i > 5]
            facts.update(n1=len(a), n2=len(b))
            if min(len(a), len(b)) < 2:
                status = "insufficient"
            else:
                facts.update(block1=mean(a), block2=mean(b), delta=mean(b) - mean(a))
        elif len(x) < 2:
            status = "insufficient"
        else:
            values = list(x.values())
            first, last = values[0], values[-1]
            if m in ("sprint10", "fly30"):
                facts["direction"] = (
                    "faster" if last < first else "slower" if last > first else "unchanged"
                )
            facts.update(
                first_week=weeks[0],
                last_week=weeks[-1],
                first=first,
                last=last,
                delta=round(last - first, 8),
                percent=round(100 * (last - first) / first, 5) if first else "undefined",
                mean=mean(values),
                median=median(values),
                sample_sd=stdev(values),
                slope=linear_regression(weeks, values).slope,
            )
    if status != "available":
        limits.append(status)
    if name in ("get_athlete_context", "get_intervention_history"):
        refs.append("context@" + s.fingerprint)
    if name == "get_metric_trend":
        if "delta" in facts and "direction" not in facts:
            facts["direction"] = (
                "up" if facts["delta"] > 0 else "down" if facts["delta"] < 0 else "flat"
            )
        facts["derivation"] = {
            "internal": "session duration (min) × session RPE",
            "rsi": "drop jump height (m) / ground contact (s)",
        }.get(m, "direct")
    return Result(
        id=digest([s.fingerprint, name, params, "tools-v2"])[:24],
        tool=name,
        args=params,
        refs=list(dict.fromkeys(refs)),
        method=method,
        status=status,
        facts=facts,
        limitations=sorted(set(limits)),
    )


def packet(s):
    calls = [("get_metric_trend", dict(metric=m)) for m in UNITS]
    calls.extend(
        (name, {})
        for name in (
            "get_measurement_quality",
            "get_training_exposure",
            "get_intervention_history",
            "get_athlete_context",
        )
    )
    calls.extend(
        ("compare_training_blocks", dict(metric=m))
        for m in ("squat", "cmj", "rsi", "contacts", "volume")
    )
    calls.extend(
        ("analyze_metric_relationship", dict(metric=a, other=b))
        for a, b in [("squat", "cmj"), ("contacts", "rsi"), ("volume", "velocity")]
    )
    if s.imported_strength is not None:
        calls.append(("get_imported_strength_session", {}))
    return [analyze(s, *call) for call in calls]
