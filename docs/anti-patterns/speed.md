# Speed evidence

What user path is slow, what dominates its cost, and which change could remove that cost?
Use an existing real trace first. Recompute the critical path as if the proposed step were free. If the maximum gain cannot affect the decision, change approach before commissioning a benchmark.
Record the workload, revision, environment, warm/cold state, sample count, timings, and relevant resource or call counters.
Choose a target and stop condition tied to the user outcome; stop when gains fall within noise or complexity outweighs value.

Compare before and after under equivalent conditions, without competing benchmark work.
When a controlled timing comparison is necessary for a performance claim, run each side at least five times in alternating order (A, B, A, B) so warmup, caches and drift favor neither, and report the median and range. A bound used to reject a candidate does not require a new experiment.
Run both sides as production runs them (release build, production flags, caches as warm or cold as production sees them); a side on defaults compares configurations, not implementations.
Call a claimed difference inconclusive when you cannot name the limiter from a profile taken during a run (derived in part from cursor/plugins pstack benchmark-checklist, MIT).
Preserve outputs and user behavior; disclose changes to the measurement itself.
Use distributions for variable latency and distinguish observed results from projections.
A local benchmark supports only its measured scope; verify the deployed path before claiming a production improvement.

Prefer removing work, then reusing a maintained implementation, before tuning parameters.
Where regression risk warrants it, use an existing stable counter or real-flow check; do not automatically add a flaky timing gate.
Choose rollout and recovery controls for the actual risk, then retire temporary compatibility or flags after cutover.
Put measurements and limits in the PR or owning performance record.

Reject speed claims based only on LOC, fewer tests, a single contended run, reduced workload, or disabled functionality.
When tuning stalls, ask whether a different algorithm or architecture removes the measured constraint.
