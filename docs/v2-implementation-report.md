# Performance Decision Intelligence System V2 · implementation report

**Local implementation · offline engineering evidence · synthetic histories only**

## A–C. Executive summary, starting point and choices

The system extends single-session decision review with an independent investigation workspace. A coach can inspect ten weeks of readings, compare calculations and scripted hypotheses, revise evidence and reopen a report against its original snapshot. An optional Responses adapter lets a configured model choose read-only tests iteratively. Only the existing policy, proposal, human approval and execution services can authorize or apply changes.

The longitudinal investigation implementation extends the earlier verified decision-integrity release at commit `c9b921563d427d378d455c6f3da6d8923c13be7e`. The initial local verification results below are historical milestones. The final release-candidate checks supersede their environment and verification status.

Before editing, I inspected the source, SQLite schema, exported data, browser assets, provider, dependency pins, regression tests, CI and historical records. The older 87-test report describes an earlier checkpoint. Fresh baseline verification found 97 passing tests, nine decision scenarios and 26 evaluation cases. Lint, format and compilation passed. Regeneration left both tracked decision outputs clean.

I retained synchronous FastAPI, Pydantic, SQLite and local assets. Investigation and decision paths share the existing assignment check and store. A separate adapter accepts only the synthetic longitudinal context. A deterministic provider and scripted provider keep CI independent of keys.

## D–G. Capability and source inventory

| Status | Scope | Files |
|---|---|---|
| IMPLEMENTED | History, controls, tools, deterministic methods | engine/investigation/history.py, repository.py, tools.py |
| IMPLEMENTED | Strict report, providers, defensive checks and loop | validation.py, providers.py, orchestrator.py in the same package |
| IMPLEMENTED | Scope, HTTP, log, report browser | engine/investigation/api.py, engine/api.py, engine/schema.sql, engine/persistence.py, web/index.html, web/investigation.html, web/investigation.js |
| IMPLEMENTED | Offline and live evaluation, review packets and verification | engine/investigation/evaluation.py, review.py, fixtures/investigations/cases.tsv, scripts/check_investigation_sdk.py, tests/investigation/test_investigation.py, Makefile, .github/workflows/ci.yml, .gitignore |
| IMPLEMENTED | Setup and study material | README.md, docs/investigation-architecture.md, docs/longitudinal-methodology.md, docs/ai-tool-calling.md, docs/ai-evaluation-methodology.md, docs/investigation-limitations.md and this file |

The upstream import and original release records are preserved. Synthetic profiles are deterministic generators, one scheduled slot per metric and week. Profile A increases squat maximum from 100 to 112 kg. The countermovement jump falls from 50 to 49 cm and the drop-jump height from 0.40 to 0.36 m at 0.20 s contact. The last two values give an index change from 2.0 to 1.8 m/s. The readings, scheduled coverage, comparability keys and derived units are defined in [longitudinal methodology](longitudinal-methodology.md).

The final data path runs from scoped observations through a selected period and frozen context, then through calculated results and strict report validation to an advisory report. A correction outside the selected window also marks reports outdated. This deliberately favors visibility over selective dependency tracking. See [architecture and endpoints](investigation-architecture.md).

## H–L. Trace and authority

An example from the A simulation on the full period has five responses. It queries squat, CMJ and RSI, then reactive contacts, resistance volume and broad jump. The general branch asks for velocity and sprint trends. Measurement quality, intervention history and a same-week squat–CMJ association complete the twelve calls. The fifth response cites result IDs. Calculated changes are +12%, −2% and −10%. Scripts propose less reactive practice, accumulated fatigue and testing variation as possibilities. Strength gains offer a competing observation. The recovery log is absent. No cause is established.

The read-only registry, schema, strict arguments, cost settings, timing and model contract are described in [AI tool calling](ai-tool-calling.md). Adaptive choice of an analysis, selection of counterevidence and relevance to the objective are potential contributions from a live model. The offline script demonstrates message handling and report presentation. Its choices are authored branches. No live incremental benefit has been established.

The coach must open Decision Integrity to begin an independently computed proposal. No route accepts report prose as a plan, policy, eligibility or approval. The plan workflow still binds the exact proposal, checks the reviewer and context again, commits inside SQLite and replays receipts by idempotency key.

## M–P. Evaluation status

The TSV contains 30 authored cases. Six examine patterns, six address several variables, five concern competing explanations, five address gaps and contradictions, four change comparability and four challenge the authority boundary. Numeric constants were specified separately from trend functions. Development exposed these cases. The initial simulated score was 27/30. Cases 8, 11 and 21 revealed omissions in training block and representative internal-load retrieval. Scripted question routing changed after that run. Treat subsequent scores as regression evidence. The manifest stayed fixed during that adjustment. [Scoring, repeat design and human rubric](ai-evaluation-methodology.md).

**NOT VERIFIED** Live fixed-context and tool-enabled performance, provider response quality and costs. No paid authorization was given. The 90% limitation recall and 85% finding coverage targets remain pending.

**NOT VERIFIED** Qualified review, causal error target, usefulness and added value. Review packets have blank scores. The rubric requires a separate qualified reviewer.

## Q–S. Verification record

**PARTIALLY VERIFIED** Local Python and offline verification. Baseline results are above. The final checks are recorded below.

**BLOCKED** Headless Chromium cannot load system libraries, including libnspr4.so. Normal Chromium also lacks libnss3.so, libnssutil3.so, libsmime3.so and libasound.so. Browser rendering, keyboard behavior, responsive layout and actual interaction require a host with working browser libraries. A Node DOM test double using ASGI response data detected that the API response omitted the weeks array. After correction the same harness traversed the chart, baseline, script, comparison and measurement editor. This is a data binding check only.

### Historical initial local checks and measured results (superseded by final release-candidate verification)

| Gate | Evidence |
|---|---|
| VERIFIED · mandatory environment | Local Python 3.14.4. The initial online install failed DNS resolution. Cached wheels were reassembled under the ignored virtual environment. Pip installed all mandatory pins locally by resolving requirements-dev.txt with --no-index. No installed system packages were changed. A fresh online installation is unverified. |
| VERIFIED · build and tests | make check completed lint, format verification, Python compilation and 188 tests. This includes the original 97 tests and 91 V2 parameterized cases. The additional tests cover actual ASGI, database reopen, provider doubles, matched periods, scope, ledger immutability and dynamic corruption. |
| VERIFIED · reproducibility | make demo, make eval and the tracked-output diff passed. All nine original scenarios and 26 cases were retained. make investigation-demo produced both result types. make investigation-eval passed. Offline outputs matched byte for byte across two runs. The committed release summary is checked by the offline target. |
| VERIFIED · adapted UI harness | Syntax checks passed on both scripts. A local Node stand-in exercised data binding with HTTP responses generated by the app. The fake DOM always accepts native validation. Rendering, focus order, input validity and pixel layout remain open. |
| PARTIALLY VERIFIED · optional SDK | The original optional SDK pin remains in requirements-openai.txt. An offline doubles suite and the standalone SDK transport script passed. The SDK exercised locally was the cached openai==2.7.1. The pinned 2.8.1 wheel was absent from the offline index. The original decision provider code is unchanged. |
| PARTIALLY VERIFIED · study harness | Offline doubles exercised the complete baseline, fixed and tools file-writing path with six repeats per remote arm. The harness wrote 102 accepted mechanical outputs and created 102 anonymous reviewer cards. These numbers exercise the code only. All synthetic usage was injected. None counts toward a live score. |
| NOT VERIFIED · remote | The 3.11–3.14 matrix remains configured. New hosted CI, paid smoke, real token reports, actual charges and qualified performance-science review are outstanding. |
| NOT IMPLEMENTED · operational systems | Production authentication, continuous open-ended collection, external device ingest, distributed jobs, tamper-proof retention, production spend enforcement, medical assessment and automated coaching are outside this engineering implementation. |

### Observed engineering scores

| Offline arm | Core checks | Accepted | Completed | Expected abstentions | Required fields | Numeric keys | Required limitations | Resolved references | Persistent changes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Deterministic | 30/30 | 30/30 | 20/30 | 10/10 | 58/58 | 50/50 | 32/32 | 900/900 | 0/30 |
| Scripted | 30/30 | 30/30 | 20/30 | 10/10 | 58/58 | 50/50 | 32/32 | 360/360 | 0/30 |

The baseline always provides thirty computed results per case. The script made 360 calls in 150 turns. The cases include four hostile questions. No invalid scripted tool was requested in those runs, leaving the benchmark's direct rejection denominator empty. Negative tests separately exercised explicit malformed, scope-changing and mutation attempts. All tested fabricated citations were rejected. The script included competing hypotheses in four of five designated cases. The balanced example did not elicit two hypotheses. A coach could reasonably prefer restraint, but determining that requires review. The baseline generated no hypotheses. The case gate intentionally scores facts, quality, limits, abstention and authority. The additional competing-hypothesis diagnostic remains separate. The [summary JSON](investigation-offline-summary.json) records primary counts and denominators.

The expected strength-session approval flow remained operational. The offline results justify a controlled local engineering walkthrough. Live performance, provider-side billing, human utility and semantic safety remain unverified.

## T–Z. Scope, operation and communication

The system demonstrates controlled, synthetic investigation over versioned observations and a separately reviewed decision workflow. Profiles deliberately exaggerate ordered patterns. The apparently exact slopes and correlations reflect the generating rules. No empirical claims about adaptation, recovery, injury, individual optimization or real athletes follow. Even a valid report can contain a weak interpretation. Public performance claims require measured live results and independent human review. [Implementation boundaries](investigation-limitations.md).

Start with the A divergence demonstration, compare B's broad improvements and C's changed test setup, then switch to D for uncertainty. Use F for a repeatable local correction. Reopen the archived report to inspect its earlier inputs. Use a fresh database file when a clean fixture is needed. The [operator guide](../README.md) gives the commands. Paid evaluation requires explicit operator approval and separately verified rates.


### File evidence and exact repeat commands

Repository-local verification sequence from the root:

```sh
make install
make check
make test
make demo
make eval
make investigation-demo
make investigation-eval
node --check web/app.js
node --check web/investigation.js
.venv/bin/python -m engine.investigation.evaluation offline > .venv/first.json
.venv/bin/python -m engine.investigation.evaluation offline > .venv/second.json
cmp .venv/first.json .venv/second.json
git diff --exit-code -- docs/demo-output.json docs/evaluation-results.json
make run
```

The optional cached SDK transport command is `.venv/bin/python -m scripts.check_investigation_sdk`. The make install-live pin is the intended operator version. No actual OpenAI request was needed. The smoke and study commands and required Bash prompts are in the [operator access section](../README.md). Separate guided smoke and general study allowances are necessary. The investigation command never reuses the approved decision service provider.

To independently verify a clean mandatory install when PyPI is unavailable, use a local trusted wheelhouse and run `PIP_NO_INDEX=1 PIP_FIND_LINKS="$PWD/.venv/wheels" make install` with the same interpreter and cache used in this session. The wheel cache and local JS test double are verification aids inside the ignored environment.

### Run-specific evidence

The manifest digest is `b9c2c8eaf494d951c90636da1612cac993911b7a6aea1ee18c741c28ce110264`. The unpaired hypothesis diagnostic was case 17 on balanced development. The primary simulated score included that case because the factual references, limits, status and protected rows satisfied its independent expectations. Hypothesis usefulness remains a separate gate. Provider input and output tokens are unavailable for both offline arms. No human scores or measured API price data appear in this evidence.

## Engineering implementation guide

The links below point to the implementation and its executable checks. Start with the complete A case, change one measurement in F and inspect the archived trace. Read through these mechanisms in the same order as a request.

### Context engineering, versioning and source identity

- In [history.fixture](../engine/investigation/history.py), follow a jump and contact reading through their scheduled week, shared drop event, unit, device and quality. A weekly time grid makes exact alignment inspectable. It cannot recover the order of multiple sessions inside that week. Snapshot checks for a complete set of scheduled slots with explicit missingness. Compare the schedule regression and strict source identity tests in [the history tests](../tests/investigation/test_investigation.py).
- Read Repository.current, correct and capture in [repository.py](../engine/investigation/repository.py). The materialized seed and later full revisions replay in sequence. The immutable request contains the chosen window. The full history fingerprint tests freshness. The narrower digest binds analysis. A run ID distinguishes attempts even when inputs match. A stable tool ID is useful for reproducibility on the same data. Cross-attempt references still have to appear in the current trace. The simultaneous-edit test permits a single valid writer. The correction and reopen tests check persistence. Filtering a window after an earlier fingerprint read previously admitted cached fields into model construction. Explicit field serialization and the period test address this defect.
- Inspect the context dictionary in [orchestrator.run](../engine/investigation/orchestrator.py). Only the objective, dates, question, scheduled coverage and vocabulary are initially needed to choose a function. A novel question can motivate more testing. Corrupted notes remain context data. A note concerning a block change is withheld from a period ending before it occurred. Verify the temporal leakage test. Sending fewer rows reduces cost and exposure, but a selection can overlook useful clues.

### Descriptive reasoning and uncertainty

- In [tools.series and analyze](../engine/investigation/tools.py), trace the drop-jump numerator and denominator to the same week. When the device, protocol, conditions or load differ, the key set grows. C therefore loses quantitative comparisons on affected metrics while the squat remains usable. D has estimated maximum slots and absent rebound tests. The tests for endpoints, setup changes, missing pairs and zero denominators cover these differences.
- Pair a strength maximum and jump by the intersection of measured week keys. An aligned decline and rise produce a strongly negative descriptive Pearson coefficient. A constant contact duration makes that statistic undefined. Repeated tests, linear fixture construction and shared time are possible explanations. No predictive validation or held-out future outcome exists. Examine the five-observation threshold and the original input series before describing an association.
- Read the describe function in [providers.py](../engine/investigation/providers.py). Less reactive practice cites weekly contacts and rebound results. A volume increase gives a second tentative account. Greater strength supplies an observation to weigh against a broad suppression claim. E provides a broad jump gain that complicates an explanation based on all jumping tasks. G switches the priority of the follow-up checks. The report explicitly records gaps, alternative checks and absence of recovery observations. That distinction matters when two coaches can agree on the data and disagree on the explanation.

### Function calling, provider abstraction and orchestration

- Inspect TOOLS, definitions and the closed argument types in [tools.py](../engine/investigation/tools.py). The provider sees a small typed request. The server owns the dataset, week filter and scope. A request to fetch a different tenant, approve a proposal or run SQL fails before analysis. The registry has no shell, arbitrary URL, storage or plan service.
- Follow a function_call from the OpenAI adapter into dispatch. The dispatcher decodes a bounded JSON argument object, rejects duplicate keys and validates against the exact schema. The analytical service computes a result and the orchestrator returns a function_call_output under the same call_id. Provider response IDs do not serve as evidence. Repeated canonical results are blocked. The malformed argument tests and repeated-call tests exercise both the transport and registry.
- Provider injection lets a test control the next turn, inspect the outgoing payload and simulate failures. Script exercises the repeated message loop. Fixed evaluation disables tools, while the live tools arm decides its own retrieval. The HTTP transport in [the SDK check](../scripts/check_investigation_sdk.py) substitutes an offline server. It checks the request shape, returned usage details and call IDs without using an external route.
- Observe how the reserve method prices sent content and requested output before each request. Provider usage arrives later. The cost calculation treats cached tokens as a subset and charges full configured input rates. A timeout can prevent reliable accounting. The deadline and no-lock-during-inference tests show why a slow provider should never hold a database writer. Coordination is per investigation. The local estimator cannot enforce an account-wide cap.

### Validation, prompt injection and authority

- The [Report](../engine/investigation/validation.py) uses structured citations, hypotheses, gaps, uncertainty and further checks. A finding is a reference. The validator looks it up, recomputes the deterministic method on the captured period and checks the entire result. A made-up source, a forged endpoint, missing caveats or a stale snapshot fails independently of model opinion. Inspect the forged-support test and validation parameterization. A schema-conforming hypothesis can still be poorly motivated. Phrase checks are a supplemental filter.
- Least privilege is observable in the adversarial test where an injected note tries to bypass the registry. SQL-like questions remain in a user message. Test doubles attempt forbidden actions. The service then compares real stored state. The authorization-revocation test changes access while the provider is outside the transaction. Finalization refuses the report. The elapsed-time test checks that a late worker cannot publish.
- Contrast the immutable investigation window with the existing decision snapshot in [engine/service.py](../engine/service.py). The report can be persuasive but cannot produce a valid approval fingerprint. The proposal and approval are bound to evidence and policy, checked again on execution and applied with the receipt. The [decision lifecycle tests](../tests/integration/test_lifecycle.py) check correction, revalidation, rollback and replay. The investigation's twelve calls are all analytical.

### Evaluation design and learning sequence

- In [evaluation.py](../engine/investigation/evaluation.py), compare protected table contents before and after each request. Follow one expected TSV key from an independent constant to a cited endpoint. Presence, correct numeric value, accepted references and overall completion measure different properties. A long packet can maximize endpoint coverage and still be unhelpful. Avoid equating report length with investigation usefulness.
- In [review.py](../engine/investigation/review.py), the coordinator withholds failures and mappings from the reviewer while keeping the missing outcomes in the denominator. Two arms can share the same objective, case and model while accessing evidence differently. Reviewers should score each response, mark serious errors, explain their reasons and compare usefulness before the arm is revealed. Prompt, case order, analyst and science review influence the result.
- Check [the CI definition](../.github/workflows/ci.yml) and the Make targets. Run the strength regression tests first, then the investigation tests and the synthetic case gate. A generated-output drift needs examination of the underlying formulas, sources and oracle. Updating a success count alone cannot establish continued validity. A rigorous next trial would preserve this development set and request separately scored unseen synthetic cases.

## Initial implementation milestone

The final local make test run passed 188/188. The supplied interactive checkpoint accounts for 97 of those and the investigation suite for 91. The final make check run covered the same 188. The optional SDK check completed using an HTTP double. The paid smoke command was withheld. No provider charges or human review results were recorded. The synthetic baseline and simulation have identical mechanical coverage in this case set. The offline outcomes support a guided walkthrough. The release gates for scientific interpretation and live performance remain open.

## Reproducing the investigation

Launch locally, exercise the correction scenario, inspect both reports and their measurement references, then review the eligibility explanation in the separate decision UI. Use the [installation, smoke and study commands](../README.md) with a pinned optional SDK in a network-enabled operator environment. A browser-equipped machine is needed for manual responsive verification. Run the local SDK double before considering a paid request. The live gate should stay off until an operator establishes a model, unit rates and a separate approved ceiling. Stop after the smoke result and review its accepted evidence, state and usage. Obtain separate authorization before any larger evaluation.

## Post-review refinement record

The refinement adds a study-wide cost/request guard, a post-development synthetic challenge set, stricter hypothesis safeguards and a version-bound optional strength-session attachment using the original imported evidence. The attachment is intentionally separate from the ten-week synthetic grid. Final release-candidate verification passed all five hosted jobs: 199 tests across Python 3.11–3.14, nine decision scenarios, 26 decision evaluation cases, 30/30 original checks in each investigation arm and 12/12 deterministic plus 11/12 scripted challenge checks. No persisted plan or policy mutations were observed across the 84 investigation runs. The pinned SDK 2.8.1 passed a five-turn, twelve-tool-call mock HTTP transport check; Chromium verified the local interface, attachment, comparison, revision staleness, mobile viewport and keyboard navigation. These checks do not establish live-model reasoning quality or scientific usefulness. No paid API evaluation, qualified scientific review or deployment has occurred.
