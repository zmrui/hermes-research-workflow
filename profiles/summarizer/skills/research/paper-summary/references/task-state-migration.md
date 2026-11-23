# Migrate and resume task-local summary state

Use for an explicitly authorized migration of existing summarizer state. The
migration deliverable is a verified state cutover, not a plan. Loading instructions
or completing migration does not authorize new reading, preparation or publication.

## 1. Establish scope and stop affected writers

Recover the exact frozen canonical source-path inventory, current manifest records,
original workspace, output directories and active task assignments. Check native
readers and matching coordinator/helper processes. Stop only task-owned dispatch
and writers, allow in-flight writes to settle, and verify their state. Do not stop
an unrelated task or impose read-only permissions on shared caches it still uses.

Select manifest rows by canonical source path, not by content hash alone: identical
PDFs in different collections have distinct ownership. Select draft/reader/history
names using path-specific output identity; select extraction caches by the chosen
source hashes, revisions by source path and run directories by verified scope.
Follow needed recovery references, including task evidence outside standard
subdirectories. Exclude foreign protection snapshots and unrelated journals.

## 2. Freeze backup and preflight target conflicts

Persist an immutable migration inventory with selected records and per-file hashes.
Archive the selected original manifest rows and recovery files only; do not copy
the whole shared manifest. Reopen the archive and verify the exact member set,
selected source set and member hashes before changing entrypoints or contracts.

If target state exists, back it up and compare records by canonical source path
and files by their expected migrated contents. Retain identical entries; merge
only nonconflicting additions. Stop on differing records or bytes instead of
choosing the newest timestamp or overwriting silently. Refuse blind execution
replay when a backup or publication receipt already exists, because it can replace
the original recovery baseline with a partly migrated snapshot. Write later
preflight checks separately from the immutable initial inventory.

## 3. Rebind a staged task copy

Transform operational absolute state paths in manifest records, nested base records,
reader packets/reports, reviews, run inventories, progress and journals. Preserve
source PDF paths, committed-summary paths and bytes, statuses, source/summary
hashes and original timestamps. Keep draft, extraction and historical-summary
bytes unchanged unless a separately reviewed content change is required.

Recompute `base_record_fingerprint` with the current revision helper's actual
canonical JSON encoding after transforming its embedded base record. Verify that
the new base record equals the new authoritative manifest row. Recheck draft-review
hash bindings and reader report/map paths; do not change a source or summary hash
to make a check pass. A COMMITTING journal needs dedicated publication recovery,
not generic path substitution.

Inspect executable wrappers separately: replacing a state prefix does not fix a
hard-coded ROOT or a root inferred from script parents. Every subprocess helper
vector must place `--workspace`, the task root and then the subcommand in that
order; programmatic operations must receive the same resolved pathlib.Path root.
Keep terminal cwd in the instruction workspace. Update active run contracts with
TASK_ROOT, manifest, frozen input scope, output directories and a paused state.

## 4. Publish state without enabling processing

Recheck the selected legacy manifest rows and snapshot files immediately before
cutover. Use the helper's actual lock conventions for a brief consistency check,
not a long global lock around copying or evidence review. Publish only the
validated task-local state and preserve any nonconflicting target records.

Retain old data and original script bytes in the verified backup. Disable only
this task's legacy executable entrypoints and add task-specific migration pointers
identifying the new authoritative manifest. Mark new ownership/progress paused
and require explicit resume. Retained legacy rows may continue serving old reader
clients; they are not a second authoritative write target for this task.

If an independently used legacy extraction-validation JSON changes bytes during
verification, compare its parsed JSON with the frozen backup. A formatting-only
change can be recorded without rewriting that shared cache; preserve the exact
snapshot in the backup and task-local copy. Investigate semantic changes rather
than accepting them merely because the source hash is shared.

## 5. Verify recovery and skip semantics read-only

- Assert exact selected source membership and record counts. Hash every source and
  current summary, preserve their paths, and follow every previous-version/history
  reference. Report zero history entries accurately when none existed.
- Verify pending journal status and base fingerprints, draft-review hashes, durable
  report/map paths and all operational recovery references. Scan operational copies
  for stale legacy-state paths; exclude intentional migration provenance pointers,
  not arbitrary failing files.
- Inspect source/summary preservation and backup integrity independently. Test that
  old task entrypoints fail before any write, and that new write entrypoints remain
  paused. Do not claim a marker file is an operating-system-level write fence.
- Use read-only `plan` and `reader-task` with explicit `--workspace`. Never use
  `prepare` to probe PARTIAL because it may replace authoritative status.
- Check old-schema skip eligibility using actual frozen old-schema job descriptors,
  and report the latest helper target-schema plan separately. An unchanged schema1
  SUMMARIZED record can retain its original skip predicate while correctly needing
  schema2 upgrade. Do not alter schemas or hashes to manufacture skips.

Check the reader's actual process arguments, mount mapping and manifest/history
lookup. A local commit does not establish reader visibility while the service
consumes another manifest. Report this gap without modifying unrelated services.
Deliver old/new manifest paths, backup and verification artifacts, migrated counts,
remaining revision stages and an explicit statement that processing was not resumed.
Clean only migration-generated staging after validation, never legacy state.

## 6. Resume only on explicit authorization

Reconcile the migrated manifest with the frozen source inventory and saved reviews;
verify workers for this task root and overlapping outputs. Keep the old global
state and entrypoints inactive even when the old manifest still contains valid
baseline summaries. Record resume authorization in task ownership and the active
run contract before changing pause gates.

Reuse completed readings and source-grounded correctness/completeness/final-quality
reviews when their source/draft hashes, baseline and evidence artifacts still
match. Recheck any scope changed by newer instructions or substantive edits; do
not replace a real missing review with hash checks. Publish reviewed retained
drafts serially using task-local `revision-commit`, read back exact manifest and
source/new/history hashes, and persist each receipt immediately. Only after the
wave audit succeeds prepare and dispatch the next bounded reader wave. Keep
reader publication status separate from helper publication status.
