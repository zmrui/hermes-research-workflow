# Summary format, schema 2 (unchanged)

One Markdown file per prepared paper. Use these exact headings and metadata.
Chinese requests use Chinese narrative, retaining English keys/headings and literal
status/classification values. Unavailable metadata: `Not reported in this PDF`.
Use the supplied source identity; verify bibliographic hints against the paper.
Separate a visible manuscript/preprint date from publication year. If only the
former is present, label Year accordingly, for example `2025 (dated preprint;
publication year not reported in this PDF)`. Do not turn collector venue/DOI hints
or an arXiv identifier's digits into PDF-confirmed publication metadata.

```text
# Paper Summary
Title: ...
Authors: ...
Year: ...
Venue: ...
DOI: ...
arXiv: ...
Paper ID: ...
Source PDF: <absolute prepared source path>
Source SHA256: <prepared hash>
PDF pages: <physical page count>
Summary status: SUMMARIZED or PARTIAL
Schema version: 2
```

## Background
Brief context necessary to understand the research question. Avoid a broad survey.

## Problem
Answer what is being solved, why it is difficult, and why obvious/existing methods
are insufficient **when the paper explains this**. Preserve property → obstacle →
affected method/reason → needed capability. Keep stage/workload scope. No invented
failed baseline or generic “large and difficult” replacement for a causal argument.

## Approach
Describe the core method and explicitly connect its mechanisms to the challenges.
Explain why it is expected to work, distinguishing author rationale from reported
support or concise reconstruction. No invented guarantee or mechanism-level proof.
Implementation details belong only when needed to understand that connection.

## Main Findings
Select the principal findings and decisive exceptions. For retained numbers include
metric, comparator and relevant workload/conditions. Prefer a few explanatory
results to a catalog. Attribute author-reported aggregates; no independent numerical
audit by default. Do not imply an ablation exists when evidence is whole-system only.

## Author-Stated Research Contributions
### Introduction
Close paraphrase of explicit contributions, with section/physical PDF page locator.
If absent, say so; any concise reconstruction must be labeled.
### Conclusion
Concise concluding contribution statement with locator. If it repeats Introduction,
note that briefly instead of reproducing the list. If absent, say so.

## Other Notable Contributions
Only additional paper-supported artifacts/findings not already captured above;
otherwise say none separately identified. Do not force a methodology label onto
ordinary use of an existing metric or experimental setup.

## Scope and Limitations
Only boundaries or gaps that materially affect the core mechanism/results or their
interpretation. Put essential qualifiers inline when possible. Avoid defensive
inventories of what the paper did not prove. PARTIAL names missing essential evidence;
selectively skipping peripheral appendices alone is not PARTIAL.

## Evidence Notes
Compact locators for core claims; inline locators need not be duplicated. Include
only source conflicts/coverage issues that change a core answer. Routine validation,
hash checks and reading logs stay out of the final prose.

## Structural Novelty Analysis
Required for every paper; follow structural-analysis.md. Reuse the evidence above,
keep each subsection concise, and do not restate the full Problem and Approach.
Keep these seven exact subsection headings with meaningful text or an evidence gap:

### Underlying Problem
### LLM/AI-Specific Structural Property
### Broken or Weakened Prior Assumption
### Resulting Research Problem
### Why Existing Approaches Are Insufficient
### New Mechanism or Design Change
### Remove-LLM Counterfactual

In the last subsection explain what remains/changes and include exactly one line:
`Classification: LLM-structural`, `Classification: LLM-amplified`,
`Classification: LLM-instantiated`, or `Classification: Unclear`.

Keep short evidence-supported explanations, not empty boilerplate. Unknown links
are stated once rather than triggering an open-ended search. There is no mandatory
word count: spend words on causal links, essential conditions and principal evidence.
Schema remains 2; the streamlined reading policy does not itself invalidate old
summaries or authorize a bulk rewrite. Explicit requested revisions use the helper.
