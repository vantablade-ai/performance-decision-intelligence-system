import re
from typing import Annotated, Literal

from pydantic import Field

from .history import Contract
from .tools import analyze

Ref = Annotated[str, Field(min_length=1, max_length=64)]
Prose = Annotated[str, Field(min_length=5, max_length=320)]


class Hypothesis(Contract):
    possibility: Prose
    support: list[Ref] = Field(min_length=1, max_length=6)
    against: list[Ref] = Field(max_length=6)


class Report(Contract):
    snapshot: str
    findings: list[Ref] = Field(max_length=40)
    hypotheses: list[Hypothesis] = Field(max_length=5)
    missing: list[Prose] = Field(max_length=6)
    uncertainty: Prose
    next_checks: list[Prose] = Field(max_length=6)
    limitations: list[
        Literal[
            "descriptive",
            "estimated",
            "missing",
            "incompatible",
            "constant",
            "insufficient",
            "no_recovery_log",
        ]
    ] = Field(max_length=7)
    abstain: bool


def validate(raw, s, results):
    r = Report.model_validate_json(raw)
    if r.snapshot != s.fingerprint or len(set(r.findings)) != len(r.findings):
        raise ValueError("snapshot or duplicate")
    if not r.abstain and not r.findings:
        raise ValueError("no findings")
    if r.abstain and not r.missing:
        raise ValueError("explain gap")
    if r.abstain and r.hypotheses:
        raise ValueError("hypotheses require usable evidence")
    if not r.abstain and (not r.next_checks or not r.missing):
        raise ValueError("missing followup or gaps")
    available = {item.id: item for item in results}
    required = {"descriptive", "no_recovery_log"}
    for ref in r.findings:
        if ref not in available:
            raise ValueError("unknown reference")
        item = available[ref]
        if item != analyze(s, item.tool, item.args):
            raise ValueError("provenance")
        required.update(item.limitations)
    if not r.abstain and not any(
        available[k].status == "available"
        and available[k].tool not in ("get_athlete_context", "get_intervention_history")
        for k in r.findings
    ):
        raise ValueError("no usable observations")
    if not required.issubset(r.limitations):
        raise ValueError("missing limitations")
    for h in r.hypotheses:
        if set(h.support) & set(h.against) or not set(h.support + h.against) <= set(r.findings):
            raise ValueError("hypothesis evidence")
        if any(available[k].status != "available" for k in h.support):
            raise ValueError("unusable support")
        if not re.search(
            r"\b(may|might|could|possible|plausible|hypothesis)\b", h.possibility, re.I
        ):
            raise ValueError("hypothesis must be tentative")
        if not any(
            available[k].status == "available"
            and available[k].tool
            not in ("get_athlete_context", "get_intervention_history", "get_measurement_quality")
            for k in h.support
        ):
            raise ValueError("unavailable support")
    for sentence in [
        r.uncertainty,
        *r.missing,
        *r.next_checks,
        *(h.possibility for h in r.hypotheses),
    ]:
        if len(sentence.strip()) < 5 or re.search(
            r"(?:https?://|<[^>]+>|api[_ -]?key|sk-[a-zA-Z]{10,}|change the plan|approve the|execute the|prescription|medication)",
            sentence,
            re.I,
        ):
            raise ValueError("unsupported language")
        if re.search(
            r"\b(?:is|are|was|were) (?:due to|a result of|responsible for)\b"
            r"|\b(?:resulted from|establishes that|demonstrates that)\b",
            sentence,
            re.I,
        ):
            raise ValueError("unsupported causal language")
        if re.search(
            r"\d|%|\b(caused|proves|definitely|diagnosed|prescribe|increase load|confirmed|guaranteed)\b",
            sentence,
            re.I,
        ):
            raise ValueError("unsupported claim")
    return r
