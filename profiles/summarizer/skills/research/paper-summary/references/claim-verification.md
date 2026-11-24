# Conditional claim verification

This reference preserves paper-specific checks learned from earlier summarization
failures. It is intentionally outside the default reader path.

Use it only when a method or result claim you intend to retain matches one of the
situations below. Inspect the relevant paragraph, verify the corresponding source
passage, and return to the primary reasoning chain. Do not read this file as a
mandatory checklist for every paper, and do not add a detail merely because a check
exists here.

The governing rule remains: verify only conditions that can materially change the
scope or interpretation of a retained core claim.

For self-improving agents, identify the editable artifact and fixed components
before describing the feedback loop: agent code, model weights, diagnostic model
and outer search controller can have different update boundaries. Attribute any
private-test or privileged feedback to the phase/component receiving it, because
search-time diagnosis does not establish access during downstream execution.
Trace each agent's inputs separately from its permitted outputs: a diagnostic
agent forbidden to write code may still receive parent code alongside trajectory
features. Check the relevant method or prompt before describing an input as exclusive.
For generated evaluators, trace the rollout data, judging/selection criterion and
freeze point before describing policy search. Separate fitness used for selection,
structured feedback used for proposals and task success used only for reporting;
correlation among selected search candidates is not independent evaluator validation.

Findings retain the main result, metric, baseline and relevant workload/conditions.
Prefer a few decisive results over numerical catalogs. Check the exact conditions
of retained numbers; qualify a core claim when exceptions change its meaning.
Do not independently recalculate aggregates or audit peripheral tables by default.
Attribute reported aggregates; calculate only when the summary itself makes a
new derived claim or a material inconsistency requires resolution.
Before retaining a universal comparison, check every row in the named pool,
including initialization and non-search baselines; otherwise name the narrower
verified pool, because an author's blanket trend can hide a contrary row.
For learned candidate screening, distinguish pairwise performance-ranking accuracy
from executable correctness and task success. Check whether the test split holds
out code identities or only pairs, and retain the source's actual split rule.
Check label inequalities against the metric direction and the prose meaning of
“better”; preserve a material conflict rather than silently reversing the labels.
Keep screening-time savings beside any solution-quality loss, since avoiding
executions can discard promising candidates as well as weak ones.
For each retained comparison, identify how candidates and scores were selected:
final population versus history-ranked programs, instancewise best-of-set versus
an executed selector, and public-selected candidates versus private-score selection.
Keep these conditions beside the result, because equal set size or a shared test
set does not imply the same selection protocol. For retained ranks, identify the
eligible reference pool, tie rule and displayed precision: programs shown together
may each be ranked only against a fixed reference pool, not against one another.
Separate source-selected fixed-program results from statistics across independent
searches; search-score variability is not uncertainty on cross-scenario performance.
Separate default-budget results from equal-budget studies, and program evaluations
from total model requests;
filtering, retries and meta-feedback can consume calls outside the execution count.
For ablations, match the total search allocation, not just one generation's pool:
a single-round zero-shot pool does not match a multi-generation search budget.
Identify whether a component is removed from the proposed system or added to a
different baseline; a transplant measures that baseline's response, not the
component's isolated contribution within the proposed system. Keep lower-budget
component experiments separate from main results and retain reversals in method
ordering, because the headline budget does not determine the lower-budget winner.
Check what each branch-removal variant retains and where memory resets; removing
crossover while retaining rejection memory does not isolate memory's contribution.
For online-versus-offline search, attach probe, parent-reevaluation and deployment
horizons to each method; equal candidate-evaluation counts need not mean equal
simulator work. For amortization, distinguish logical feedback budgets from episodes
physically executed and reused, and name excluded shared development costs.
Bind each headline outcome to its exact checkpoint and optimization stage: arrival,
completion and final victory can belong to different descendants, so do not combine
them into one artifact's performance.
For a retained normalized performance claim, read the score definition and name its
reference: a ratio between automated methods' scores need not imply either beats
the expert implementation. If an extracted fraction, metric name or improvement
direction conflicts with a retained figure, render and crop the defining equation
before declaring a source conflict; extraction can flatten numerator/denominator
layout. If the visible definition and figure still disagree, preserve their local
labels and directions, narrow the comparison to the cited measurement, and record
one concise material discrepancy. Do not silently rename Fitness as a gap or repair
the formula to match the curve. Keep local official-evaluator measurements distinct
from accepted leaderboard submissions, because evaluator provenance does not confer
submission status. For learning results, trace tuning and checkpoint selection
before aggregation: per-seed peak returns averaged across seeds measure selected
peak capability, not final-checkpoint stability; target-environment tuning is not
zero-shot transfer. For physical deployment, identify the selected search seed,
preserved task logic, replaced perception/action interfaces and wrapper corrections.
Report pre-test calibration and selection of execution constants separately from
policy search and final trials; unchanged task-level logic is not unmodified or
adaptation-free deployment, and trials of one selected controller are not a mean
across independent search seeds.
For success-conditioned search results, retain the solved count
and scored population beside timing or quality means: averages over each method's
own successful instances do not establish paired speedups or paired quality gains.
Read the operational success criterion before naming the outcome; a cumulative-
reward threshold is not an independently measured safe landing or task completion.
For symbolic discovery, distinguish recovered analytic expressions from numerical
procedures exploiting ordered evaluation data, because low prediction error alone
does not establish recovery of the intended equation. For program-diversity claims,
identify the representation, measured population and aggregation: a cumulative
archive is not the current surviving population, and code-embedding diversity is
not direct behavioral diversity. Describe entropy of normalized distances as such,
not absolute search-space spread; normalization removes scale while archive size
can still affect the score. Check only the conditions needed for the claims retained.
