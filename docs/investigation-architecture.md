# Investigation architecture and local API

## How a question reaches a coach

```mermaid
flowchart TD
    U[Performance Data Reliability System exports] --> I[Existing typed strength import]
    I --> P[Read-only imported session projection]
    P --> S
    H[Locally generated ten-week history] --> R[Versioned observations]
    R --> S[Scoped immutable window]
    S --> A[Analytical registry]
    S --> O[Orchestrator]
    O --> M[Configured provider]
    M -->|function arguments| O
    O -->|validated parameters| A
    A -->|calculated results| O
    O -->|candidate report| V[Recompute citations and verify limitations]
    V --> F[Check assignment and current history]
    F --> L[(Investigation log)]
    L --> W[Advisory workspace]
    I --> E[Decision evidence and deterministic policy]
    E --> D[Eligible options and proposal]
    D --> C[Coach approval of exact proposal]
    C --> X[Revalidate and commit or reject]
```

A separate link lets the operator switch workspaces. No plan update, approval, execution method, DB handle or HTTP client enters the analytical registry. Context includes a synthetic goal, bounded period and availability. The provider operates on compact results. Each full result keeps its inputs and method locally. A live model may request a different test in response to quality concerns. The server injects scope and controls all reads. The engine records the actual path, even for failed attempts.

The dashboard resolves data through the application's stable database. The existing resettable strength sandbox may temporarily use a different SQLite file. Resetting a decision demonstration leaves the V2 log in the base database. The imported-strength endpoint reads the stable base evidence store and returns the current version, source, session and original measurement views. It can therefore show corrected provenance. It is a separate one-session projection; the longitudinal profiles use only the local generator. The single imported session does not determine a longitudinal slope.

## Storage and interruption

The additive schema in [schema.sql](../engine/schema.sql) is reapplied at initialization. The append-only investigation_log records tenant, athlete, synthetic profile, actor, run ID, UTC recording time, sequence, event kind and JSON body. Scope index, unique seed, creation and final markers support repeat startup. The existing persistence layer creates immutable update and delete triggers. Existing decision databases require no destructive migration. No external service or sibling checkout is required. A privileged SQL operator can tamper with a local database.

1. A serialized transaction verifies the assignment with the decision engine, materializes a synthetic seed once and replays corrections in ascending sequence. The configured week grid is closed. New observations are seeded at revision one. Changes to scheduled slots must include a complete observation, next revision and expected full-profile hash. Identical current retries return the current context. Older, conflicting, gapped or mismatched source/setup edits fail. Invalidation appends a tombstone. Correcting an invalidated reading requires the next revision. The web API restricts data entry to scheduled slots.
2. Creation saves the exact selected window, actor, request, profile hash and model ID under a fresh run UUID. The report points at the window hash. Sorted JSON and SHA-256 bind identities, objective, notes, order, setups, qualities, readings and revisions. The conservative freshness check includes the entire profile and objective. Changes in another profile do not expire this one.
3. The investigation service releases the writer before calling the provider. Short authorized transactions record requests, usage, rejected batches and validated deterministic results. This serializes SQLite writes but permits edits and revocations during inference.
4. Finalization rechecks assignment and history under the write lock. A changed profile suppresses publication. Revocation records cancellation and denies access. Completed historical reports keep their state, stale flag, original observations and result trace. Listings omit snapshots, reports and traces. The last fifty reports are selectable in the UI. Offset pagination is available through the API.
5. An unfinished run more than one hundred seconds old is displayed as interrupted. This is a read-time classification. There is no recovery worker and no automatic retry. A storage failure may leave an incomplete record. Launching a new POST creates a distinct investigation. Re-reading an ID is safe. Check the log before retrying a paid request.

## HTTP contract

Use the local synthetic assignment header from the demo on the prefix `/tenants/demo/athletes/athlete-01`. The demo mapping is public. An actor must have current scope access. Both tenant and athlete are derived and checked outside tool parameters. Query profile defaults to A for reads. Period boundaries are inclusive and require at least two weeks within weeks one through ten. The profile selector chooses an alternative synthetic athlete history under the existing local athlete slot. Profiles have independent logs.

| Route after athlete prefix | Success and input |
|---|---|
| GET /history | 200, optional profile, start and end. Rows, units, calculated trends, dates, quality and profile revision hash. |
| GET /history/imported-strength | 200, current decision import with repository, source commit, import version, session and original observation identities. |
| GET /history/revisions | 200, correction log with actor and time. |
| POST /history/revisions?profile=A | 200, expected fingerprint and full observation in the request. Returns the resulting fingerprint. Increment revision explicitly. |
| POST /investigations | 201, profile, start, end, question, mode and optional imported-strength attachment. Synchronous. Check state even on successful HTTP creation. |
| GET /investigations | 200, profile and pagination. Default twenty, maximum fifty. |
| GET /investigations/{id} | 200, original snapshot, event chronology, usage, trace and validated report when available. |

The trace holds successful tool results with source refs and sanitized rejection events. A separate report URL is unnecessary. Inspect the generated schemas at /docs. Invalid input returns 422, unknown scope resources 403 or 404, missing identity 401, disabled spend 403, stale writes 409, oversized requests 413 and local SDK unavailability 503. Investigation phase errors produce a persisted terminal state. Inspect reason for incomplete output, refusal, timeout, budget, duplicate tools or rejected reports. The demo serializes errors without exposing arbitrary provider bodies.

## States and trust boundaries

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> INVESTIGATING
    INVESTIGATING --> COMPLETED
    INVESTIGATING --> INSUFFICIENT_EVIDENCE
    INVESTIGATING --> FAILED_VALIDATION
    INVESTIGATING --> PROVIDER_UNAVAILABLE
    INVESTIGATING --> BUDGET_EXHAUSTED
    INVESTIGATING --> CANCELLED
    INVESTIGATING --> STALE
    INVESTIGATING --> INTERRUPTED
```

A separate stale flag can change after completion. Historical limitations remain inspectable. A deterministic correction in the synthetic editor belongs only to that profile. A decision-evidence correction must still go through the original import flow before it can affect decision validity. The optional live CLI uses fresh generated snapshots. Free-form dashboard questions are offline-only to keep remote input synthetic.


### Recovery inspection

Capture IDs immediately after the POST returns. Use the profile-scoped list during a long synchronous request or after a lost connection. An aged in-flight entry is shown conservatively as interrupted. The event list exposes the initiator, request count, cap reservation, cumulative usage if present, successful or rejected observations and the final disposition. Request and usage counters are compacted into the detail representation. Declined model output is represented by a sanitized failure state.

Example with the default public synthetic identity and loopback service:

```bash
base=http://127.0.0.1:8000/tenants/demo/athletes/athlete-01
curl -fsS -H 'X-Demo-Key: demo-coach-key' "$base/history?profile=C&start=1&end=10"
curl -fsS -H 'X-Demo-Key: demo-coach-key' -H 'Content-Type: application/json' -d '{"profile":"A","mode":"simulated","question":"Compare testing conditions and jump patterns."}' "$base/investigations"
curl -fsS -H 'X-Demo-Key: demo-coach-key' "$base/investigations?profile=A&limit=5"
```

Example measurement IDs follow w1.squat. A compound identity includes the local synthetic source, tenant, athlete, profile, scheduled event, metric and revision. Weekly dates, event and training block are deterministic functions of the scheduled week. The raw revision metadata is visible on the chart and the editor. History reads include the complete profile fingerprint for compare-and-swap. Detail additionally contains the period fingerprint. History setup changes are immutable in this editor. A change of testing setup has its own observation in the generated grid.

## Optional imported strength context

Investigation requests can explicitly attach the base evidence store's actual current `ImportedEvidence` plus dispute flag. The same scoped SQLite transaction captures the attachment and longitudinal snapshot. `get_imported_strength_session` uses the existing deterministic strength analytics and preserves the source date, commit, import version and evidence identifiers. It does not pool these observations with the generated weekly series. Freshness comparisons include the attachment only when requested. An upstream revision or dispute therefore makes a dependent report stale without invalidating unrelated investigations.
