# Installation

1. Install Hermes separately; the locally verified revision is in hermes-version.txt.
   Use its existing authenticated collector and summarizer profiles, or create those
   profiles using Hermes before linking. No credentials belong in this repository.
2. Inspect profiles/*/config.example.yaml and apply only intended settings to real
   config.yaml. Existing live configuration is not overwritten by our installer.
3. Choose the runtime Hermes home, instruction workspace, corpus root and backup
   directory. Run scripts/install-local.py with --hermes-home, --workspace, --backup
   to preview, then add --apply after affected sessions/readers are idle.
4. Helpers support HERMES_COLLECTIONS_ROOT and HERMES_SUMMARIZER_CWD environment
   overrides. Set the real summarizer terminal.cwd to the same instruction workspace.
   The documented /mnt/data paths are existing-install defaults; on another host
   configured paths take precedence and must be passed in reader task contracts.
   Every task helper call still needs explicit --workspace TASK_ROOT before its
   subcommand; cwd and task state are deliberately different.
5. Copy summary-browser/.env.example to .local/browser.env (ignored by Git), supply
   absolute corpus, existing annotations and legacy state paths plus UID/GID.
   Start with `docker compose --env-file .local/browser.env -p summary-browser
   -f summary-browser/compose.yaml up -d --build`. For the existing Tailscale bind,
   also pass `-f summary-browser/compose.tailscale.yaml` and set TAILSCALE_IP.

The reader auto-discovers COLLECTIONS_DIR/*/state/summary-manifest.jsonl. Local
records override legacy records for the same source; legacy manifests remain a
compatibility source. Histories resolve relative to their owning state directory.
Collections outside COLLECTIONS_DIR are not auto-discovered; mount/configure those
explicitly before expecting publication. The annotation database stays at its
existing external path; never silently initialize a different empty database.
