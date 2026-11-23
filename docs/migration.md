# Code cutover and rollback

This migrates code, not PDFs, summaries, task manifests or authentication.

1. Inventory source paths and current service settings; back up custom source,
   live config locally, and SQLite via its backup API. Hash protected corpus files.
2. Copy only selected source/instructions/tests into Git. Review staged content for
   secrets and runtime data. Record dependency revision and retain third-party notices.
3. Test from repository paths. Update absolute environment paths before relocating
   Compose; its old relative mount defaults must not follow the source directory.
4. With affected readers idle, run install-local.py --apply. It moves old custom
   code to the selected backup and links the original entrypoints to the repo.
   It never replaces whole profiles or modifies authenticated live configuration.
5. Build the browser from this repo using the SAME Compose project name, ports and
   existing annotation mount. Preserve the old source directory for rollback; mark
   it as retired and use the repository deployment command going forward.
6. Verify actual Hermes skill discovery, helper commands, service health, manifest
   selection/history, annotation preservation and protected hashes before pushing.

Rollback links with `python scripts/rollback-links.py BACKUP/links.json --apply`
while affected workers are idle. Roll back the reader with its original Compose
files/project name and original mounts, or rebuild a known-good Git revision.
Restore the annotation backup only for confirmed corruption, not routine code rollback,
so new user edits are not lost. Local backups and deployment env never enter Git.

Task-state migration is a separate operation governed by the migration skill; do
not rewrite running task packets just because code now lives under Git.
