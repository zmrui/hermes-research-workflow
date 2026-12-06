# Hermes Research Workflow

Source repository for a multi-agent research-reading workflow built on
[Hermes Agent](https://github.com/NousResearch/hermes-agent): a collector, a
per-paper summarizer and a summary reader. Hermes itself is an external dependency,
not copied into this repository.

- Collector: scholarly discovery, public metadata, permitted PDF retrieval and provenance.
- Summarizer: core problem–challenge–method–finding extraction plus required Structural
  Novelty Analysis, schema 3, resumable task-local state and parallel readers.
- Reader: current committed summaries, history and PDF-identity reading annotations.

## Agent flow

```text
seeds / topic
     │
     ▼
┌────────────┐  PDFs + metadata + provenance   ┌──────────────────────────────┐
│ Collector  │ ───────────────────────────────▶│ Summarizer coordinator (Sol) │
│  profile   │   research-collections/<name>/  │  control plane               │
└────────────┘                                 │  inventory → packets →       │
                                               │  dispatch → validate → commit│
                                               └──────┬──────────────▲────────┘
                                         reader packet│              │draft + report
                                                      ▼              │
                                               ┌──────────────────────────────┐
                                               │ Leaf readers (Terra), ≤5 ∥   │
                                               │  content plane: one paper,   │
                                               │  one draft, no sub-agents    │
                                               └──────────────────────────────┘
                                                      │ exact-byte commit + manifest
                                                      ▼
                                               ┌──────────────────────────────┐
                                               │ summary-browser (read-only)  │
                                               └──────────────────────────────┘
```

Design points:

- **Control plane / content plane split.** The coordinator schedules, recovers state,
  deduplicates completion events, validates identity and schema, and commits. Readers
  own paper interpretation and wording; the coordinator publishes their drafts
  byte-for-byte and sends substantive repairs back to a reader instead of editing.
  See [coordinator-contract.md](profiles/summarizer/skills/research/paper-summary/references/coordinator-contract.md).
- **Flat, bounded delegation.** `max_spawn_depth: 1`, at most five concurrent readers;
  readers cannot spawn agents, search the web or touch shared state.
- **Resumable, task-local state.** Each task root keeps its own manifests, drafts,
  history and run records, so interrupted or compacted sessions resume deterministically
  ([summary_state.py](profiles/summarizer/skills/research/paper-summary/scripts/summary_state.py),
  [revision_state.py](profiles/summarizer/skills/research/paper-summary/scripts/revision_state.py)).
- **Explicit revisions.** Upgrading a published summary goes through a gated,
  pointer-switch publication that retains history and survives interruption.
- **Deterministic tooling around agents.** Stdlib-only helpers and tests cover the
  scholarly APIs, reader contract, revision state machine and browser.
- **Sources as untrusted data.** Readers treat paper text as data, and the browser
  never writes collector or summarizer state.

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

## License

MIT, see [LICENSE](LICENSE). Third-party components keep their own licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
