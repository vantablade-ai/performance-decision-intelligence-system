# Longitudinal observations and calculations

These are designed teaching histories. All figures use synthetic training and standardized monitoring dates. The definitions below are engineering conventions for this dataset. There is no fitted prediction model.

## Generating and identifying the readings

[history.py](../engine/investigation/history.py) generates profiles A–J on a ten-week grid starting 3 August 2026. Each scheduled week contains sixteen source slots. A slot has a stable week and metric ID, event identity, revision, synthetic origin, metadata for the protocol, conditions, equipment, associated load and repetitions, quality and a finite value or explicit null. The period ISO dates mark the scheduled week. The timestamp property assigns a synthetic noon UTC anchor. Block I contains weeks one through five, block II weeks six through ten. Same-week tests are analytically aligned. This schedule does not assert that all exercises happened simultaneously.

A profile, tenant and athlete together identify a history. The local seed persists on first use. The SQLite correction stream preserves prior versions and invalidated readings. A context ID covers the selected history. Each analytical result cites the underlying observation ID and revision. In the dashboard expand a result, then its snapshot readings. The editor offers manual correction, estimation, missingness and invalidation. Device and protocol remain part of the original record. A different test setup belongs in a separate event. Only the ten scheduled weeks are supported by the editor.

Measured inputs enter the eligible calculation. Estimated readings are separately counted and may be charted in gold. A missing or invalidated observation leaves a gap. A derived point is missing when any component is absent, estimated if any remaining component is estimated and calculated only when all are measured. A protocol or equipment transition anywhere among the measured inputs suppresses pooled endpoint comparisons. Inspect the relevant side of the transition by narrowing the period. No interpolation, backfilling, estimated-to-measured promotion or reuse of an earlier revision occurs. The synthetic history is descriptive. Plausible ranges are basic input checks; they cannot certify instrument accuracy.

## What the numbers mean

| Measure | Method and interpretation |
|---|---|
| Maximum squat and Romanian deadlift | Direct standardized single-repetition tests in kg. Treat estimated maxima separately. No rep-to-maximum formula. |
| Bar velocity | Mean concentric squat speed in m/s at specified kg. Match exercise, load, protocol, conditions and station. A fixed absolute weight can represent a different relative effort over time. |
| Countermovement and broad jump | Separate cm measurements. Vertical height with hands on hips and horizontal displacement from standing address different tasks. |
| Reactive strength index | Same drop event's rebound height in metres divided by ground contact seconds, expressed in m/s. Both inputs have their own device and setup key. The index uses the standard drop test and is distinct from modified RSI using time to takeoff. View both components; equal ratios can conceal different strategies. [Drop-jump RSI interpretation](https://pubmed.ncbi.nlm.nih.gov/29182434/). |
| Short and flying sprint | Separate electronic-gate protocols in seconds. Check start, approach, segment, environment and timing method. A time decline means faster performance. No pooling across distances. |
| Resistance exposure | Sessions per week, total external kg × repetitions and weekly representative intensity as percent of maximum. Weekly volume is a separate recorded summary. Intensity is averaged, never added. |
| Reactive and sprint practice | Weekly contact count and sprint metres are separate totals. No conversion into equivalent lifts. |
| Representative internal load | Duration in minutes × session RPE on a ten-point scale. These are arbitrary units for one representative session per week. No extrapolation across the unobserved sessions. The schedule's weekly totals and representative values have different denominators. [Session RPE background](https://pubmed.ncbi.nlm.nih.gov/33508782/). |

The intervention note documents the transition to an additional resistance session at week six. There is no recovery log. The representative session provides RPE and duration under a common event. Rate of perceived exertion is an athlete-reported score. Its measured label describes a recorded response, not a direct physiological measurement.

## Deterministic methods

- Calculate endpoint difference as last eligible reading minus first. Divide that difference by the first and multiply by one hundred for percent. A zero initial value leaves relative change undefined. Raw endpoints stay in source units. The first and last measured weeks and coverage identify truncated series. Estimated readings and missing values can therefore shorten an apparent observation period.
- Trends use at least two comparable measured observations. Report arithmetic mean, median, sample standard deviation with denominator n−1 and ordinary least-squares slope against actual week number. A gap retains its elapsed time. Slope units are metric units per week. There is no universal threshold for a material change. Display rounding can differ from the stored float.
- Compare blocks only when each has at least two measured points. Subtract the block I mean from the block II mean. These are descriptive block means, independent of fitted slopes. Weekly totals have separate units. Partial totals are sums of observed entries. The software never adds a sprint distance to lifted mass.
- Pair distinct variables on exact scheduled week within a profile and window. Use Pearson product-moment correlation for at least five shared measured weeks with varying inputs. Preserve the list of paired weeks and reject missing setup matches and constant series. The five-pair rule is a local reporting floor. These highly regular profiles can produce extreme correlations driven by common time trends. No lag search, significance tests, independent-sample assumption, forecast or causal attribution.
- Tool history and context calls list observations or records. Their measurement refs, result arguments and time window allow reconstruction. History can return mutually incompatible readings side by side, with limitations. A quantitative trend across them is blocked.

## Demonstration profiles

A and G share the main changes but differ in objective. B improves across squat and jumps. C changes station, velocity load, sprint environment and drop procedure. D lacks exposure and late jump and session data and has estimated maxima. E mixes vertical, horizontal, sprint and rebound directions. F begins as a clean copy for the correction exercise. A and F share deliberately identical test values under different context IDs. H models a strength plateau with rebound improvement, I mixed changes and incomplete testing, and J a mid-block equipment/environment change. Declines and improvements remain observations of the synthetic profiles.

A worked correction uses profile F. The first maximum at 100 kg and the last at 112 kg give +12%. Change week one's maximum to 105 kg and save revision two. The same period now yields +7 kg and about +6.667%. The history hash changes even for an edit that leaves the number unchanged because source revisions matter. The old report still shows 100 kg at revision one. This demonstrates temporal integrity independently of any eligible strength prescription.


## Joining setup, exposure and result identity

Series matching forms a tuple of device, protocol, conditions, load and reps for each source channel. History C switches the barbell velocity load from 80 to 90 kg at a different station. Its countermovement jump uses a second station. Both sprint segments move outdoors. A changed drop setup affects both jump and contact records. The two input records for an index must identify the same event and protocol. Profile D leaves scheduled contacts and jump height absent, later vertical-test and duration slots missing, and both maximum series estimated. A representative session under the local contract is one paired RPE and duration observation per week. Exposure totals describe independent accumulated units over the weeks with readings. A change in a pair's joint coverage can change a correlation even where its endpoint trends are stable.

The chart's synthetic event coordinates are derived from the weekly index as 12:00 UTC. Its period selector applies to all registry reads. Use source history to check a value against its quality and known conditions. The local log can preserve an equivalent submission as a no-op. The content digest of the first revision retains source setup and revision. Selecting a previous report reopens the earlier observations even after later edits.
