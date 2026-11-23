#!/usr/bin/env bash
set -euo pipefail
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
python -m unittest discover -s "$repo/tests/collector" -v
python -m unittest discover -s "$repo/tests/summarizer" -v
(cd "$repo/summary-browser" && python -m unittest discover -s tests -v)
