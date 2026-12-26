# AI tool calling and output controls

## Selecting evidence

The provider abstraction in [providers.py](../engine/investigation/providers.py) accepts a message sequence, allowed definitions, output cap and request timeout. A turn supplies requested calls, final structured text or failure, plus usage where reported. The orchestrator, rather than the SDK, owns replay and termination. The prompt version is v2. All history, user content and tool observations are labeled untrusted synthetic data. A fresh context supplies a selected-period digest, dates, objective, intervention when relevant, question, scheduled weeks, vocabulary, canonical units and measured coverage. No database connection, authorization token, V1 approval, evaluation labels enters the prompt. The optional attached session is exposed only through its scoped analytical result, not as unrestricted raw records.

The deterministic provider calculates a broad packet. The script has a predefined sequence with branches for blocks and session questions. The controlled live arm receives function definitions and compact context, with no answer packet. The fixed arm receives a bounded packet, the same question and report contract and zero tools. Full source references are kept server-side. Model-facing outputs carry the result identifier, arguments, method, status, facts and flags. Coverage in a context header helps a model ask informed questions and never licenses an unsupported finding.

## Registry

[tools.py](../engine/investigation/tools.py) is the complete allowlist. Inputs are closed, strict Pydantic schemas. The schema for a single metric enumerates the source labels plus derived RSI and internal load. A second metric uses the same enumeration. The history window is already selected and cannot be rebound in a call.

| Function | JSON properties | Output and boundaries |
|---|---|---|
| get_athlete_context | none | Objective and observation dates. |
| get_metric_trend | metric | Matched endpoints, sample coverage, unit, dispersion, change, weekly slope and measurement references. |
| compare_training_blocks | metric | Block means and counts. Insufficient when either block has fewer than two observations. |
| get_training_exposure | none | Coverage and independent summaries by unit. No combined workload index. |
| analyze_metric_relationship | metric, other | Pair weeks, count and descriptive Pearson coefficient when eligible. Identical arguments rejected. |
| get_measurement_quality | none | Per-series quality counts and setup flags. |
| get_testing_history | metric | Scheduled values with quality and equipment. Opening this test history permits inspection of exceptions. |
| get_intervention_history | none | Recorded change in the selected period. |
| get_imported_strength_session | none | Optional separate dated imported session, source identity, measured set observations and provenance. |

Every result is bound to the snapshot, tool version, name and normalized arguments. Events retain the full strict result and revision IDs. Result facts use method-specific keys. An unavailable trend may report counts and unit, with the quantitative change absent. A schema mismatch, foreign property, unknown function, repeated identifier, repeated normalized computation or malformed JSON terminates the request. Raw rejected parameters stay out of the event stream. Duplicates are local to one investigation.

## Provider contract

The OpenAI adapter calls `client.responses.create` with strict function definitions, the final JSON schema under `text.format`, a maximum output count, store disabled and no automatic retries. After a batch, each function call and corresponding function_call_output returns through the same call_id. All prior steps are replayed in the local message sequence; the code has no dependency on a stored provider conversation. It uses public GPT model identifiers. Select a model supporting Responses, function calls and strict structured outputs. Opaque encrypted reasoning continuation is supported when returned; hosted tools, web search, arbitrary assistants and external tool servers are outside the supported protocol. Pricing, availability, tier limits and account permission must be checked by the operator.

The service retains the existing optional openai==2.8.1 pin. That keeps the earlier provider on the same dependency and provides the required Responses create parameters. The mandatory environment does not import the SDK during standard runs. The optional offline transport check exercises the installed SDK with a local HTTP double. Strict generation support, completed output and account access still require paid verification. [Responses function calling](https://developers.openai.com/api/docs/guides/function-calling) · [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) · [Python SDK source at the pin](https://raw.githubusercontent.com/openai/openai-python/v2.8.1/src/openai/resources/responses/responses.py) · [Model capability listing](https://developers.openai.com/api/docs/models/gpt-4.1-mini).

## Bounded request and failure behavior

The local loop permits six turns including the final report, three calls per batch and twelve in all. Tool argument JSON is limited to 512 bytes. No model property changes a tool's scope. Requests use a maximum of 2,000 generated tokens each, within 6,000 cumulative and 24,000 cumulative input. Before calling, reserve 512 plus half the serialized UTF-8 byte count, rounded down, plus the maximum requested output for cost. This heuristic prices schema and replayed text too. Its accuracy varies by input. The provider supplies actual input and output counts, with cached and reasoning details recorded as subsets. The USD estimate charges all input at the configured standard rate and all output at the supplied output rate. Cache discounts, special pricing, taxes and unknown usage can affect actual charges. Per-run controls provide an engineering estimate. Hard spending control needs independent provider-account limits.

The adapter disables SDK retries. A twenty-second request timeout and ninety-second wall-clock limit bound the foreground loop. A timed-out remote operation may still complete and be billed. A daemon thread can outlive the local deadline; it has no store, review credential or execution access. Incomplete turns, refusals, absent usage, invalid reports and SDK errors fail closed. Provider error bodies and raw prompts from failed calls are excluded from persisted failure details. No fallback switches the provider to a script. Each accepted report stores a model name, prompt/tool version, latency, usage if metered and price assumptions if configured. An incomplete metering flag means actual total usage is unknown. Expanding an archived report gives UTC events, selected calculations, observations and cited refs. No hidden chain of thought is requested.

## Validation

[validation.py](../engine/investigation/validation.py) parses the independent Pydantic schema, rejects fields outside it, binds the snapshot, disallows duplicate findings, resolves IDs against this invocation and recalculates cited results. A hypothesis must reference a usable source. Support and counterevidence cannot overlap. Hypotheses, limitations, missing observations, uncertainty and proposed follow-up checks have separate bounded fields. Inadequate evidence can lead to an explicit abstention. Factual numbers are computed and rendered from the cited method output. Unusable tests cannot support a pooled change. Qualitative limitations must include the cited flags. The prose filter rejects numerals, selected diagnostic or imperative claims and certain unsafe patterns. It can reject valid prose or miss semantic errors. A clinician or coach must still judge the interpretation. Support for a reference proves the calculation's identity and provenance; it cannot prove that a suggested mechanism explains the observation.

## Spend control

Read the [operator instructions](../README.md) before enabling the provider. Pricing variables use USD per million tokens. Failure to set any required value leaves the paid web option disabled. The local web allowance is a single guided run by the primary synthetic actor per app instance, protected by a process-local lock. Restarting the process creates a new allowance. Run one worker on loopback. The public demo key can be reused by anyone with access to that instance. Disable the web gate after an authorized demonstration. The CLI has a separate authorization flag and fresh output directory. A local .env file is ignored by Git and the project uses process environment variables. Keep secrets in the operator's credential manager.


### Replaying the adapter locally

The SDK transport check uses the actual public Responses interface on the installed SDK with a mock HTTP transport, a non-routable test URL and a fake key. A five-turn exchange requests twelve calculations. The receipt's test counts of 615 input and 435 output tokens are synthetic transport fields. The mandatory suite separately exercises missing usage, incomplete output, redaction, forged references, timeout and reported-usage overflow. No API key is required for these tests.

The pinned SDK 2.8.1 has passed the hosted mock HTTP transport check. Verify current model compatibility and account access before a separately authorized smoke call. The offline transport test does not establish remote model behavior.

The hosted transport test uses the pinned SDK and mock HTTP responses including an opaque encrypted reasoning continuation. For reasoning models, the provider requests `reasoning.encrypted_content` with `store=false` and forwards bounded opaque continuation items during the same investigation; these are not exposed in report traces or persisted. Live compatibility remains unverified.
