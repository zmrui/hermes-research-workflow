# Operations

Maintain source in this repository. Old custom-skill paths are compatibility
symlinks, so edits through Hermes also change tracked source; review git diff before
committing. Upstream skill/profile installers can replace these links: verify them
after upgrades, and never accept replacement without preserving local changes.

For future updates: inspect git status, test, wait for affected readers to settle,
update code, reload instructions, then rebuild the browser only if its code changed.
The active-run contract remains authoritative; instruction reload is not automatic
permission to resume a paused run. Duplicate completion events do not cancel ACTIVE
runs. New jobs use schema 3 with three Problem and three Approach subsections; required
Structural Novelty Analysis remains intact. No subsection word counts apply.
Missing author explanations remain explicit evidence gaps, not inferred motivation
or limitations. Unchanged completed summaries retain their schema and are skipped;
request an explicit revision to upgrade them. Already prepared schema 2 jobs can
finish under their assigned schema. Reload paper-summary and regenerate unassigned
reader packets for new work; do not change packets used by active readers.

The browser reads task-local manifests plus the legacy fallback, never writes
collector/summarizer state, and stores user annotations separately by source SHA256.
Independent task roots with disjoint output scopes may run concurrently.

No automatic git push or cron sync is configured. Push reviewed source changes to
the private origin; exclude runtime files and check GitHub visibility before first
publication. Never use `git clean -fdx` on a live installation containing local config.


Hermes currently logs an outside-skills-directory warning for these explicit
repository symlinks. Actual catalog discovery and skill_view were verified; no
security gate was disabled. Review the link targets if this warning changes.
