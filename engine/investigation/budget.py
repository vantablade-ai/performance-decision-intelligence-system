"""Sequential study-wide estimates; not a provider-side billing guarantee."""

import json
import os
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

from .providers import Stop


@dataclass
class StudyBudget:
    ceiling: float
    max_requests: int
    attempts: int = 0
    metered_requests: int = 0
    metered_usd: float = 0.0
    unresolved_usd: float = 0.0
    pending: float | None = None
    halt_reason: str | None = None
    ledger: Path | None = None

    def __post_init__(self):
        if not isfinite(self.ceiling) or self.ceiling <= 0:
            raise ValueError("positive finite study budget required")
        if type(self.max_requests) is not int or not 1 <= self.max_requests <= 1000:
            raise ValueError("study request cap must be an integer from one to one thousand")

    @property
    def can_attempt(self):
        return (
            self.halt_reason is None
            and self.pending is None
            and self.attempts < self.max_requests
            and self.metered_usd + self.unresolved_usd < self.ceiling
        )

    def reserve(self, limits, estimate, cap):
        amount = limits.cost(estimate, cap)
        if (
            not self.can_attempt
            or not isfinite(amount)
            or amount <= 0
            or self.metered_usd + self.unresolved_usd + amount > self.ceiling
        ):
            self.halt_reason = self.halt_reason or "study_allowance_exhausted"
            self.persist()
            raise Stop("STUDY_BUDGET_EXHAUSTED")
        self.attempts += 1
        self.pending = amount
        self.persist()

    def settle(self, limits, usage):
        if self.pending is None:
            raise RuntimeError("missing study reservation")
        reserved = self.pending
        amount = limits.cost(usage["input_tokens"], usage["output_tokens"])
        self.pending = None
        self.metered_requests += 1
        self.metered_usd += amount
        if amount > reserved or self.metered_usd > self.ceiling:
            # Do not keep spending after a preflight underestimate.
            self.halt_reason = "actual_usage_exceeded_reservation"
            self.persist()
            raise Stop("STUDY_BUDGET_EXHAUSTED")
        self.persist()

    def abandon_pending(self):
        if self.pending is not None:
            # A timeout or unknown usage can still be billed remotely.
            self.unresolved_usd += self.pending
            self.pending = None
            self.halt_reason = "unmetered_request_requires_reconciliation"
            self.persist()

    def persist(self):
        if self.ledger is not None:
            temporary = self.ledger.with_suffix(".tmp")
            temporary.write_text(json.dumps(self.summary(), indent=2))
            temporary.replace(self.ledger)

    def summary(self):
        return dict(
            ceiling_usd=self.ceiling,
            max_requests=self.max_requests,
            attempted_requests=self.attempts,
            metered_requests=self.metered_requests,
            metered_estimated_usd=round(self.metered_usd, 8),
            unresolved_reserved_usd=round(self.unresolved_usd, 8),
            pending_reserved_usd=round(self.pending or 0, 8),
            halt_reason=self.halt_reason
            or ("request_cap_reached" if self.attempts >= self.max_requests else None),
            usage_complete=self.attempts == self.metered_requests,
        )


def study_settings(limits, smoke=False):
    budget = os.getenv("PDIE_INVESTIGATION_STUDY_BUDGET_USD")
    requests = os.getenv("PDIE_INVESTIGATION_STUDY_MAX_REQUESTS")
    if smoke:
        budget = budget or str(limits.budget)
        requests = requests or str(limits.turns)
    if not budget or not requests:
        raise ValueError("explicit total study budget and request limit required")
    return StudyBudget(float(budget), int(requests))
