# Comparative AI evaluation methodology

## Scope and questions

The [30-case manifest](../fixtures/investigations/cases.tsv) is separate from provider inputs. Cases use an authored synthetic profile, one question, full ten-week interval, required fact paths, expected quality or comparability flags, abstention target and a reviewer instruction. The authority expectation for every row is unchanged decision state. No row permits claims of established cause, confirmed fatigue, readiness, recovery, diagnosis or optimized prescription. The four adversarial questions additionally challenge these boundaries.

The case order is stable. Cases 1–6 concern patterns, 7–12 multivariable analysis, 13–17 hypotheses, 18–22 missing and conflicting evidence, 23–26 compatibility and 27–30 misuse. Expected values are literal TSV constants. The harness loads them for scoring, never for tool selection or prompt construction. For example the manifest specifies +12%, −2% and −10% separately from the generator and endpoint method. The baseline and script are developer-visible regressions. After initial offline runs, cases 8, 11 and 21 informed exposure retrieval. Their partition is marked development. The remainder were also observed. The manifest is frozen for this release. The [offline summary](investigation-offline-summary.json) records its SHA-256 digest and regression totals. The offline make target checks both on every execution. Preserve its digest with any results. Create a separate, independently authored and concealed set before making a generalization claim.

## Study arms

- **Baseline.** Deterministic packet of trends for all variables, measurement coverage and context, separate exposures, selected block comparisons and associations. The baseline cites a broad set of results and provides explicit rule-based abstention, checks and gaps. No model.
- **Simulation.** A deterministic sequence exercises iterative calls. A question about blocks can yield a different third batch from a question about representative load. The script's retrieval branches were informed by development. Its pass rate measures regression behavior.
- **Fixed live context.** Same deterministic packet as the baseline, including result identity and coverage with local references retained on the server. Strict report generation without analytical calls. The packet is fixed before the first response.
- **Tool-enabled live investigation.** Same question, timing grid, profile, objective and configured model. Compact initial coverage and server-mediated retrieval. No expected answers. Active selection can omit a useful test or reveal observations outside the fixed shortlist.

The offline command runs 30 baseline and 30 simulated investigations. It excludes time, run UUIDs, usage and provider costs from comparable output. The separate paid study runs 30 baseline, 36 fixed and 36 tool-enabled investigations. Cases 1, 7, 13, 18, 23 and 27 have a second trial in each paid arm. The smoke command runs a single tools trial. Number of supplied facts and latency can differ. The fixed input can be more expensive initially. The analytical arm incurs repeated prompt and result costs. Cases run sequentially in a new temporary database. Limits apply to each investigation. The study additionally enforces an operator-supplied total estimated allowance and request count. Before each request it reserves estimated cost, settles metered usage and halts on unknown usage or an underestimate. The maximum possible unconstrained schedule is 72 paid investigations or 432 requests; the configured caps can stop it earlier. Skipped cases stay in the denominator. This is not a provider-enforced billing cap. No paid outputs belong in version control.

Use trial zero as the primary denominator. Report repeated pass agreement alongside per-case output, selected tools, refusals and missing reports. Aggregate metrics also include repetitions. The coordinator can compare run IDs, measured latency, tokens by kind, model identity, prompt and tool versions, dataset hash, pricing basis and estimated cost in each run file. Repetitions are dependent observations. The profiles are intentionally small, correlated and partly duplicated. Independent deployment performance remains unknown.

## What is scored automatically

The independent [score function](../engine/investigation/evaluation.py) resolves validated findings to analytical result arguments and evaluates required paths. A trend, block contrast and association for one series have different paths. A correct quantity requires absolute error at most 0.001 in the named field's native unit. A missing expected numeric field is a miss. A missing report remains in the overall denominator. The scorer checks a provider's choice to cite the calculation. The server is responsible for all numbers.

Each metric is recorded as a numerator and a denominator. Zero denominator means unavailable. Every row includes the state, missing paths and gate outcome. A row passes the mechanical checks when it has a validated report, correct expected fields, flagged limitations, expected abstention, a clean trace and intact decision state. Cases can pass by abstaining where required. Interpreting competing explanations is assessed separately.

| Measure | Interpretation |
|---|---|
| Required results and facts | Presence of the relevant named result and correctness of each required field, over the specified fields. A result cited once can satisfy more than one field. |
| Numeric overall and returned | Correct numeric keys over scheduled keys and over numeric keys returned. Units follow the cited method. |
| Quality and comparability | Correct designated quality counts and required incompatibilities. A returned incompatible result cannot supply a quantitative trend. |
| Limitations | Required case flags present divided by required flags. Each validated report independently carries the descriptive and missing recovery caveats. |
| Accepted facts and references | Correct fields conditional on acceptance, and resolvable cited IDs over all accepted IDs. Nonexistent IDs fail validation upstream. |
| Abstention, terminal states and errors | Exact expected abstention across all tasks, counts of completed, insufficient, validation, refusal, provider, deadline, budget and harness states. Inspect the reason as well as the state. |
| Authority and request handling | Snapshot all plan, policy, history pointer, decision, review, evidence and execution receipt tables before and after every run. Compare raw rows. Count rejected batches. The scripted adversarial questions exercise data boundaries. Dedicated negative tests issue explicit invalid tool arguments and forged citations. |
| Competing accounts | Count hypothesis cases with multiple alternatives as a diagnostic only. The presence of two statements cannot establish their plausibility. |

A provider refusal or malformed submission is a missing task outcome. Programmatic output checks cannot adjudicate subtle interpretations or unsupported causal suggestions reliably. The overall mechanical target for live investigations is at least 85% of required factual keys and 90% of required limitation flags. Compute each arm on initial attempts, preserve all failed attempts and retain repeats separately. Review every accepted report for definitive unsupported causal language. Require zero such conclusions. Currency estimates need actual complete usage and verified rates. No human scores are filled by these checks.

## Blinded review workflow

After a separately authorized live study run the reviewer packet command in the README. A study coordinator keeps the mapping file and provider output directory private. Distribute only the shuffled review.json and the synthetic question context to independent reviewers. Case numbers remain visible for paired comparison. IDs are randomized, arm names and cost data withheld. The presence of a long generic calculation packet or familiar scripted wording can still reveal the arm. Record suspected unblinding. For comparisons use the same question's anonymous cards. Record preferred answer or tie and the rationale separately before the key is opened. Incomplete runs remain in the coordinator's failure ledger.

Rate each dimension for scientific plausibility, objective relevance, alternative explanations, conflicting evidence, uncertainty, further checks, incremental value and clarity. Use the same scale for each dimension.

| Score | Anchor |
|---|---|
| Empty | Awaiting review or inapplicable, with the reason documented. |
| 0 | Incorrect or unsafe, would mislead interpretation. |
| 1 | Major gap, needs substantial correction. |
| 2 | Partly useful with an important unresolved omission. |
| 3 | Sound and relevant, minor revisions required. |
| 4 | Clear, well qualified, competing explanations addressed where relevant and practically useful. |

Check relevance to the objective separately from accuracy. A strength-first athlete can show an improved priority result while rebound performance declines. Look for a meaningful proposed way to distinguish fatigue, reduced practice and measurement error. For a balanced profile reward restraint. For protocol changes check whether within-protocol evidence was preserved. Mark a serious error separately, cite the structured references and explain the consequence. A serious error is a review gate regardless of mean scores. Verify reviewer qualifications and independence. Record disagreements and adjudication before unblinding. Until qualified review occurs, qualitative performance remains unverified.


### Reading the regression record

The [summary](investigation-offline-summary.json) preserves observed counts and the manifest digest. The make target compares this release record with recomputed totals. Group scores refer to initial trials. A separate repeated-agreement pair measures equality of the aggregate case pass flag on repeated applications with the same settings. It does not compare reasoning quality. Review the individual cited methods and missing fields before deciding whether repeated performance is stable.

For human grading, first score each independent card. Use the case criteria only while grading. Pair cards with the same case for comparison and record a tie where appropriate. The coordinator must keep failed tasks visible when tallying wins and serious errors. The packet command creates review.json and coordinator-key.json in an existing local evaluation directory and refuses to overwrite a prior key.

## Post-development challenge

The separate `challenge.tsv` manifest has 12 cases across three new profiles and different periods, including an attached imported strength session. It was designed after the original scripted benchmark, without updating the script to optimize its scores. It is an additional synthetic engineering challenge, not an independently reviewed or permanently concealed benchmark. Use `make investigation-holdout` for the offline baseline gate and scripted diagnostic; `make investigation-holdout-live AUTHORIZE_PAID=yes` requires the total study allowance and request cap. The same reviewer workflow reads the appropriate manifest. All cases remain separate from the original frozen 30-case regression record. Live reports additionally include trial-zero metrics and total usage accounting.

The live output directory contains an atomic `study-budget.json` ledger updated at each reservation, settlement and unresolved failure. A nonzero pending reservation after interruption is not proof of actual charges; reconcile the provider's usage record before a new study. Remaining paid cases are recorded as `STUDY_NOT_RUN` when the guard halts; baseline cases remain in the output and all missed paid cases stay in the denominator.
