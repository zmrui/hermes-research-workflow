# Hermes Research Workflow

Private source repository for a collector, a per-paper summarizer and a summary
reader. Hermes itself is an external dependency, not copied into this repository.

- Collector: scholarly discovery, public metadata, permitted PDF retrieval and provenance.
- Summarizer: core problem–challenge–method–finding extraction plus required Structural
  Novelty Analysis, schema 2, resumable task-local state and parallel readers.
- Reader: current committed summaries, history and PDF-identity reading annotations.

## Setup and validation

See [installation](docs/installation.md), [migration](docs/migration.md) and
[operations](docs/operations.md). Run `bash scripts/check-installation.sh` with Python
3.10+ and Poppler (`pdftotext`, `pdfinfo`) installed. Tests use isolated temporary
fixtures; collector tests mock API traffic. Docker Compose is needed for the reader.
No new Python environment is required by these stdlib helpers. Hermes keeps its
existing separately managed runtime.

Runtime data stays outside Git: authentication, live profile config, sessions,
corpus PDFs/webpages, summaries, per-task manifests, drafts/history and annotations.
Use config.example.yaml as a reference overlay, not a replacement for authenticated
profile configuration. Never copy an entire Hermes data directory into this repo.

Installed custom skills and workspace instructions link back here. Edit source here,
review and test it, then commit. Do not run skill auto-editing during a release
cutover. Reload instructions in existing sessions after changes; preserve active
reader assignments and regenerate future packets under the new instructions.
