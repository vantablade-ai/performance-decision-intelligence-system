# Investigation scope and operating boundaries

## Appropriate use

The project explores how an athlete support team might investigate a mismatch between several descriptive measures while retaining review and execution safeguards. Potential uses include source-quality review, repeat-test planning and structured case discussion. The history, observed values, interventions, scopes, prices supplied during tests and scripted interpretations are synthetic. No participant contributed data. This version has no clinical purpose, risk forecasts or autonomous programming. No trained performance predictor, fine tuning, real wearable connector or literature retrieval system is included.

### Measurement interpretation

- In a scheduled weekly profile the squat load is a synthetic tested maximum. The original controlled strength-session measurements are separate. One-repetition performance can reflect practice, instruction or equipment differences. Synthetic linear changes and repeated constants are intentionally simple.
- Protocol matching uses exact setup tuples. A changed station rejects pooled velocity change even if a real calibration study might support a conversion. The editor conservatively freezes the original equipment and setup. A new device series would require explicit ingest development.
- The chart displays source values including individual estimates. Gaps, test setup and history can be reviewed even where a pooled comparison is suppressed. A representative-session score omits other weekly internal loads. Recorded zero exposure differs from an absent log.
- A ten-point series offers little resolution on ordinary within-athlete variation and testing error. Week-level alignment can hide test order, elapsed hours, or reverse causation. Season, scheduling and concurrent modifications can explain shared trends. No minimally important change or reliability coefficient is established.
- Hypotheses are tentative suggestions for review. They may remain incomplete, biased by the prompt or contradicted by other data. Missing counterevidence citations indicate unresolved questions. Independent experts must assess whether a check is safe and pertinent. Neither schema compatibility nor referenced facts certify scientific merit.

### Software scope

The dashboard assumes a trusted single operator, local synthetic sessions and one loopback process. Demo identities are public and all assigned reviewers can inspect the athlete's stored questions and reports. Do not expose this application to a shared network. A server-side web allowance is process-local. Multiple workers or repeated starts would create more allowances. There is no real identity assurance, record-level privacy system, secret vault, remote deletion, automated retention or disaster recovery.

SQLite transactions recheck authorized scopes at capture and completion. The service can serialize corrections and refuse stale writes. There is no hard protection against database administrators, external tampering, physical failures, malformed database pages or deletion of the SQLite file. Restore an entire consistent backup with its WAL. A new profile is generated on the first authorized use. The demonstration is a closed ten-week grid, with synthetic bootstrapping and revision editing. It has no general new-athlete or open-ended event ingest endpoint. Scope selection is explicit and isolated. A history editor cannot reprogram the decision sandbox.

The evaluator compares protected tables before and after each run. That detects persisted changes within the local DB. A temporary mutation that was completely reversed could evade before-and-after comparison. Mutation attempts go through no analytical capability. Injected attack tests cover deliberately incorrect names, scope keys, function inputs and reports. The absence of damage in these tests cannot establish general prompt-injection resistance. Report validation recomputes observations and enforces a restricted prose contract. A paraphrased categorical claim can still evade the lexical check. Reviewer training and a human release gate remain important.

### Outstanding evidence

The optional provider has offline request and response tests. An actual remote call can refuse, time out, choose a less useful analysis, emit an invalid schema or incur unreported usage. A fixed packet may be too large for a lower operator cap. The model may consume the final allowed turn asking for more tools. The code reports these outcomes. No background retry, distributed queue, production cost service, persistent multi-worker allowance, cancellation API or live QA environment exists. There is no guaranteed cancellation of an in-flight provider request. Offline data coverage and regression tests are engineering measurements. Reviewer ratings, real-model accuracy, genuine causal safety, production latency and added decision quality remain pending.

The post-development challenge remains synthetic and is visible in the repository; it is not evidence of generalization or scientific validity. Attached imported strength evidence is a separate dated synthetic export, not live upstream synchronization. The study-wide spending guard is a conservative local estimate; provider-side charges can remain unknown or exceed estimates, and an unmetered request halts further paid calls.
