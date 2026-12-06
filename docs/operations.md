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
origin; exclude runtime files and scan new history for private paths, credentials
or unpublished paper content before pushing. Never use `git clean -fdx` on a live
installation containing local config.


Hermes currently logs an outside-skills-directory warning for these explicit
repository symlinks. Actual catalog discovery and skill_view were verified; no
security gate was disabled. Review the link targets if this warning changes.


## Coordinator/reader model split

The summarizer is intentionally split into a Sol control plane and Terra content
plane. Keep the live summarizer profile's main model on its chosen Sol model and set
`delegation.model: gpt-5.6-terra` so leaf paper readers use Terra while inheriting
the parent's provider and credentials.

The repository installer does not overwrite live config.yaml. Apply this setting
manually to the real summarizer profile before starting new reader jobs. Regenerate
only unassigned reader packets after the change; do not restart active readers solely
for the model split.

Coordinator content ownership follows
paper-summary/references/coordinator-contract.md: Sol schedules, validates and
publishes; Terra owns paper interpretation and summary wording. A substantive content
repair must return to a Terra reader rather than being written by Sol.
