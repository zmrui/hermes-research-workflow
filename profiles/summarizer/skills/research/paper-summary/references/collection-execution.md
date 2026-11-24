# Parallel readers and focused coordinator acceptance

## Ownership and preparation

Keep cwd `/mnt/data/paper-summarizer`. Use the task-local state rules in SKILL.md;
every helper invocation includes `--workspace "$TASK_ROOT"` before its subcommand.
One coordinator owns each task root and overlapping output scope. Independent
collections with distinct roots and disjoint outputs may run concurrently.
Default concurrency is three readers; raise only on explicit instruction, up to
five. Count live readers across waves. The parent remains the coordinator model;
delegated readers use the configured delegation model while inheriting the parent
provider/credentials unless separately configured. Readers are leaf agents and may
not spawn children. A single paper may use the direct reader workflow.

Read coordinator-contract.md before running a collection. The coordinator owns the
control plane only; reader drafts are content-plane outputs and are preserved unless
a new reader repair produces replacement text.

Before dispatch, persist the finite canonical source-path inventory, task root,
output directories, authorizing user request, ACTIVE run status and any explicit
pilot gate. Use source paths, not row numbers in a later shrinking plan, as identity.
Do not broaden revision-only scope to previously unsummarized papers.
Capture helper JSON stdout directly; do not parse a terminal display as raw JSON.
Save packets but print only counters and selected identity/status fields.

## Prepare and dispatch

1. Reconcile the manifest, retained drafts/reviews and live assignments. Reuse valid
   work. Call prepare serially only for selected pending paths. Use explicit revision
   helpers for already-committed summaries requested for revision.
2. Save prepared packets and obtain each assigned draft path from its packet.
3. Build `python "$HELPER" --workspace "$TASK_ROOT" reader-task --pdf ABS`
   (add `--revision-run RUN` for a revision). Preserve output_schema identity/hash
   constraints and pass the complete context. If stored in a packet file, require
   reading that file. Inspect the composed context after any wrapper additions;
   updating the helper alone does not remove stale appended requirements. For an
   already-prepared but unassigned job, regenerate only reader-task, retaining its
   source/hash and draft assignment. Do not rewrite packets used by live readers.
4. Delegate at most the available slots. Immediately persist delegation ID, child
   IDs, exact source paths/hashes and packet paths in a per-wave dispatch record,
   then update active_wave before a progress reply or unrelated work: interruption
   after dispatch can otherwise leave live readers recorded only as PREPARED.
   Updating active_wave must not erase earlier dispatch identity. If dispatch was
   interrupted before persistence, reconcile the returned handles or live child list
   with the saved packets and record the existing assignment; do not dispatch again
   merely because progress still says PREPARED.
5. Readers use the compact skill/format/structural instructions, prepared extraction
   and focused reading. They write one draft plus a durable completion JSON; separate
   argument maps and review reports are optional, not default deliverables.

## Completion and continuity

The saved collection authorization covers successive waves. A completion event is
transport, not a new permission boundary. First match its delegation ID and exact
source paths/hashes to the saved dispatch. Unknown events are retained for identity
resolution; never use active_wave as a substitute for an old event's identity.

| Event and run state | Action |
| --- | --- |
| Fresh completion, ACTIVE | Validate identity/schema/status; publish the reader draft as produced, or route a material blocker to a reader repair; continue authorized pending work. |
| Duplicate completion, ACTIVE | Reconcile receipt; no duplicate review, commit or reader. Return to the active run and continue pending work. |
| Old-batch event while another wave runs | Handle only its recorded assignments, then return to the live wave; never dispatch a second copy. |
| Completion while PAUSED/explicitly stopped | Preserve results; no commit or next-wave dispatch until resumed. |
| COMPLETE run, duplicate event | Acknowledge/reconcile only; no new inventory. |
| Real ownership conflict or unresolved publication failure | Retain work and report the specific blocker; do not overwrite another run. |

Deduplicate by delegation ID plus canonical source path and prepared hash, including
results already under review. End event reconciliation without ending the ACTIVE
collection run. A progress/status question or instruction reload does not require
renewed authorization for that run. A migration with an explicit pause still does.
After context compaction, recover authorization and state from the durable contract
and current instructions; do not turn a reference-only handoff into a new request,
but do not discard established ongoing authorization solely because an old event
was delivered. Honor newer stops and higher-priority instructions.

When Hermes delivers results only between turns, end a waiting turn with an
in-progress status. Do not poll transcripts/drafts or build sleep loops. On delivery,
resume this event-and-run workflow. Never call the collection finished while its
authorized pending inventory remains.

## Preservation-first acceptance and publication

Verify prepared identity/source hash, assigned draft path, schema and status. Run the
deterministic summary validator. If these checks pass and no material blocker is
already known, publish the reader draft as-is. The coordinator does not perform a
second editorial or source-review pass merely because it is a stronger model.

Do not rewrite, polish, condense, expand or add caveats, limitations or qualifiers to
a reader draft. Do not search for hypothetical misunderstandings or reviewer
objections. If an actual blocker requires source inspection, inspect only the bounded
passage needed to determine whether a repair is necessary. If substantive repair is
needed, delegate that exact repair to the configured reader model with the current
draft and an instruction to preserve unaffected text. The coordinator never supplies
the replacement prose itself.

For explicit revisions, retain the three required review objects for compatibility.
They attest publication eligibility of the reader-owned revision and do not authorize
coordinator content edits.

Commit serially through the helper, read back the selected manifest record and verify
saved output/hash. Save each receipt immediately; do not wait for the entire wave
before recording successful commits. Reconcile the wave and dispatch the next pending
wave under the same authorization, without requesting another “continue”. Only a
user-specified pilot gate, actual pause or real blocker stops progression.

If a wrapper fails after the helper has published, inspect its saved receipt and
read back the exact manifest target before retrying. Separate publication success
from bookkeeping failure: verify source, assigned draft, output hashes and all
substantive record fields, then repair only the receipt/progress record. If the
sole difference is an upsert-managed timestamp such as updated_at, retain the
manifest's authoritative value; do not repeat publication or relax identity,
content or status checks. Gate next-wave preparation on successful reconciliation,
since failure later in a command chain does not roll back earlier commits.

Preserve PARTIAL only for gaps affecting the requested core coverage. Interrupted
execution is recoverable PENDING, not evidence the PDF is unusable. Valid drafts and
reviews survive pauses/migrations; recheck only portions invalidated by changed
hashes or substantive requirements. Never delete outputs or edit manifest hashes
to force revision. See explicit-revisions.md for transactional publication and
 task-state-migration.md for authorized state cutover.

## Final reconciliation and optional delivery bundle

Join the frozen inventory to the current manifest by canonical source path, not a
directory glob or collection field assumed to exist. Assert unique paths, exactly
one status per selected path, and status counts summing to the inventory size.
Verify source/current-summary hashes and the assigned schema structure (schema 3 for new jobs), including
the concise LLM/AI role explanation and one allowed Classification (legacy
seven-subsection drafts remain accepted). For revisions,
also verify retained old bytes and referenced history hashes. Count PDF paths and
distinct source hashes separately; report SUMMARIZED separately from source-limited
PARTIAL, even when both are settled for the run. These are mechanical publication
checks, not authorization for another source-evidence review or bulk rewrite.

If packaging, derive members only from those current manifest records. Include a
concise linked contents/status report with each PARTIAL's specific essential gap;
exclude superseded versions, drafts, transcripts and extraction caches unless
requested. Reopen the archive, test integrity, assert the exact member set and
compare each archived summary's bytes/hash with the verified current file. Save
the final audit and only then set the run contract to COMPLETE. Keep earlier
contracts/dispatches as historical records rather than mistaking them for live state.

Before claiming reader publication after a task-local migration, inspect the live
reader's explicit manifest argument, not only the application's default. If the
reader is containerized, compare the mounted manifest's bytes/hash with the task
and legacy manifests; a container path alone does not identify its host source.
Read its history-path resolution too when reporting revision-history visibility.
Do not change the reader service merely to complete a summary run; report an
unsynchronized reader separately from verified manifest commits and delivery files.

Finish with counts, output/state paths and material failures/coverage gaps. Report
that no automatic literature search, ranking or cross-paper synthesis was performed
only if relevant; do not add corpus-level research conclusions.
