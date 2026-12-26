import json
from queue import Empty, Queue
from threading import Thread
from time import monotonic
from uuid import uuid4

from pydantic import ValidationError

from engine.persistence import DomainError

from .history import UNITS, day
from .providers import (
    FORMAT,
    PROMPT,
    Limits,
    OpenAIProvider,
    Provider,
    Script,
    Stop,
    compact,
    describe,
)
from .tools import TOOLS, analyze, definitions, packet
from .validation import validate


def bounded_call(provider, messages, tools, cap, timeout):
    """A synchronous SDK read timeout alone cannot bound a streaming socket trickle."""
    inbox = Queue(maxsize=1)

    def invoke():
        try:
            inbox.put(provider.respond(messages, tools, cap, timeout))
        except Stop as exc:
            inbox.put(exc)
        except Exception:
            inbox.put(Stop("PROVIDER_UNAVAILABLE"))

    Thread(target=invoke, daemon=True).start()
    try:
        value = inbox.get(timeout=timeout)
    except Empty:
        raise Stop("TIMEOUT") from None
    if isinstance(value, Stop):
        raise value
    return value


def dispatch(s, call, seen):
    cid, name, raw = call
    if len(raw.encode()) > 512:
        raise ValueError("oversize")

    def unique(pairs):
        data = dict(pairs)
        if len(data) != len(pairs):
            raise ValueError("duplicate property")
        return data

    args = json.loads(raw, object_pairs_hook=unique)
    result = analyze(s, name, args)
    if result.id in seen or cid in seen:
        raise ValueError("repeat")
    seen.update([result.id, cid])
    return result


def run(repo, q, provider: Provider | None = None, limits=None, fixed=False, study=None):
    start = monotonic()
    limits = limits or Limits()
    if repo.profile != q.profile:
        raise DomainError("profile_mismatch")
    if q.mode == "baseline":
        provider = None
    if (
        q.mode == "live"
        and provider
        and isinstance(provider, OpenAIProvider)
        and limits.budget is None
        and getattr(provider, "requires_budget", False)
    ):
        raise DomainError("verified_pricing_required", 403)
    if q.mode == "simulated":
        provider = Script()
    if q.mode == "live" and provider is None:
        raise DomainError("live_disabled", 403)
    model = provider.model if provider else "rules-v2"
    run_id = uuid4().hex
    s, fingerprint = repo.capture(run_id, q, model)
    trace = []
    observed_turns = 0
    usage = dict(input_tokens=0, output_tokens=0, cached_tokens=0, reasoning_tokens=0)
    turns = attempted = 0
    state = "FAILED_VALIDATION"
    report = reason = None
    seen = set()

    def remaining():
        left = limits.deadline - (monotonic() - start)
        if left <= 0:
            raise Stop("TIMEOUT")
        return left

    def log(result):
        repo.record(
            run_id,
            "tool",
            dict(
                turn=turns,
                source="packet" if fixed or q.mode == "baseline" else "requested",
                result=result.model_dump(),
            ),
        )
        trace.append(result)

    try:
        context = dict(
            snapshot=s.fingerprint,
            start_date=day(s.weeks[0]),
            end_date=day(s.weeks[-1]),
            conventions="Two blocks: first through fifth week and sixth through tenth week. Estimated readings excluded. No recovery log.",
            notes=s.note if 6 in s.weeks else "No intervention in period",
            question=q.question,
            objective=s.objective,
            weeks=s.weeks,
            blocks={"I": [w for w in s.weeks if w <= 5], "II": [w for w in s.weeks if w > 5]},
            metrics=UNITS,
            coverage={
                m: sum(r.metric == m and r.quality == "measured" for r in s.rows)
                for m in UNITS
                if m not in ("rsi", "internal")
            },
        )
        if s.imported_strength is not None:
            context["imported_strength"] = (
                "Separate dated session attached. Inspect with get_imported_strength_session; "
                "do not merge it with the synthetic weekly observations."
            )
        if fixed or q.mode == "baseline":
            for item in packet(s):
                log(item)
            context["packet"] = [compact(item) for item in trace]
        if q.mode == "baseline":
            raw = describe(context, context["packet"]).model_dump_json()
        else:
            messages = [dict(type="message", role="user", content=json.dumps(context))]
            tools = [] if fixed else definitions(s.imported_strength is not None)
            while True:
                if turns >= limits.turns:
                    raise Stop("BUDGET_EXHAUSTED")
                cap = min(2000, limits.outputs - usage["output_tokens"])
                estimate = (
                    512
                    + len(
                        json.dumps([PROMPT, messages, tools, FORMAT], ensure_ascii=False).encode()
                    )
                    // 2
                )
                limits.reserve(usage, estimate, cap)
                with repo.transaction() as db:
                    if repo.context(db, q.include_imported_strength).fingerprint != fingerprint:
                        raise Stop("STALE")
                timeout = min(remaining(), limits.timeout)
                turns += 1
                repo.record(run_id, "request", dict(turns=turns, cap=cap, reserved_inputs=estimate))
                try:
                    if q.mode == "live":
                        if study is not None:
                            study.reserve(limits, estimate, cap)
                        turn = bounded_call(
                            provider, messages, tools, cap, min(timeout, remaining())
                        )
                    else:
                        turn = provider.respond(messages, tools, cap, timeout)
                except Stop:
                    raise
                except Exception:
                    raise Stop("PROVIDER_UNAVAILABLE") from None
                if q.mode == "live" and (
                    not isinstance(turn.usage, dict)
                    or not {"input_tokens", "output_tokens"} <= turn.usage.keys()
                ):
                    raise Stop("MISSING_USAGE")
                for k, v in turn.usage.items():
                    if k not in usage or type(v) is not int or v < 0:
                        raise Stop("MISSING_USAGE")
                    usage[k] += v
                if q.mode == "live":
                    observed_turns += 1
                    repo.record(
                        run_id, "usage", dict(usage=usage.copy(), metered_turns=observed_turns)
                    )
                    if study is not None:
                        study.settle(limits, turn.usage)
                remaining()
                if (
                    turn.usage.get("output_tokens", 0) > cap
                    or usage["output_tokens"] > limits.outputs
                    or usage["input_tokens"] > limits.inputs
                    or (
                        limits.budget is not None
                        and limits.cost(usage["input_tokens"], usage["output_tokens"])
                        > limits.budget
                    )
                ):
                    raise Stop("BUDGET_EXHAUSTED")
                if turn.error:
                    raise Stop(
                        turn.error
                        if turn.error in {"REFUSAL", "MISSING_USAGE", "INCOMPLETE", "TIMEOUT"}
                        else "PROVIDER_UNAVAILABLE"
                    )
                if turn.final is not None:
                    if (
                        not isinstance(turn.final, str)
                        or turn.calls
                        or len(turn.final.encode()) > 24000
                    ):
                        raise ValueError("mixed or oversized")
                    raw = turn.final
                    break
                if not turn.calls:
                    raise ValueError("empty")
                if (
                    fixed
                    or len(turn.calls) > limits.batch
                    or attempted + len(turn.calls) > limits.calls
                ):
                    repo.record(
                        run_id, "tool", dict(rejected="batch_or_mode", count=len(turn.calls))
                    )
                    attempted += len(turn.calls)
                    raise Stop("BUDGET_EXHAUSTED")
                outputs = []
                for call in turn.calls:
                    attempted += 1
                    try:
                        cid, name, args = call
                        if (
                            not isinstance(cid, str)
                            or not 0 < len(cid) <= 128
                            or not isinstance(name, str)
                            or not isinstance(args, str)
                        ):
                            raise ValueError("invalid")
                        item = dispatch(s, call, seen)
                    except (ValueError, TypeError, KeyError, ValidationError, RecursionError):
                        repo.record(
                            run_id,
                            "tool",
                            dict(
                                turn=turns,
                                rejected="invalid_or_duplicate",
                                name=call[1] if len(call) == 3 and call[1] in TOOLS else "unknown",
                            ),
                        )
                        raise ValueError("rejected") from None
                    log(item)
                    outputs.append(
                        dict(
                            type="function_call_output",
                            call_id=cid,
                            output=json.dumps(compact(item)),
                        )
                    )
                continuation = turn.continuation or [
                    dict(type="function_call", call_id=cid, name=name, arguments=args)
                    for cid, name, args in turn.calls
                ]
                messages.extend(continuation + outputs)
        validated = validate(raw, s, trace)
        remaining()
        state = "INSUFFICIENT_EVIDENCE" if validated.abstain else "COMPLETED"
        report = validated.model_dump()
    except Stop as exc:
        reason = (
            str(exc)
            if str(exc)
            in {
                "BUDGET_EXHAUSTED",
                "STUDY_BUDGET_EXHAUSTED",
                "STUDY_USAGE_UNKNOWN",
                "TIMEOUT",
                "STALE",
                "REFUSAL",
                "MISSING_USAGE",
                "INCOMPLETE",
                "PROVIDER_UNAVAILABLE",
            }
            else "PROVIDER_UNAVAILABLE"
        )
        state = (
            reason
            if reason in ("BUDGET_EXHAUSTED", "STUDY_BUDGET_EXHAUSTED", "STALE")
            else "PROVIDER_UNAVAILABLE"
        )
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        reason = "invalid_output_or_call"
    except DomainError as exc:
        if exc.status != 403:
            raise
        state = "CANCELLED"
        reason = "authorization_revoked"
    if study is not None:
        study.abandon_pending()
    cost = (
        limits.cost(usage["input_tokens"], usage["output_tokens"])
        if limits.budget is not None and turns and turns == observed_turns
        else None
    )
    return repo.finish(
        run_id,
        fingerprint,
        dict(
            state=state,
            reason=reason,
            report=report,
            usage=usage if observed_turns else None,
            metered_turns=observed_turns,
            usage_complete=observed_turns == turns if q.mode == "live" else None,
            estimated_usd=cost,
            price_basis=dict(
                input_per_m=limits.input_rate, output_per_m=limits.output_rate, cap=limits.budget
            )
            if limits.budget
            else None,
            turns=turns,
            calls=attempted,
            elapsed_ms=round(1000 * (monotonic() - start)),
            access="fixed" if fixed else q.mode,
            prompt="v2",
            tool_version="v2",
        ),
        include_imported_strength=q.include_imported_strength,
    )
