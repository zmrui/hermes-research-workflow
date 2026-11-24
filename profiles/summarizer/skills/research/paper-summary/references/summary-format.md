# Summary format, schema 3

One Markdown file per prepared paper. Chinese requests use Chinese narrative while
retaining the exact English headings, metadata keys and literal status/classification
values below. Unavailable metadata is written as Not reported in this PDF.

Verify bibliographic identity against the assigned PDF. Collector metadata is only a
hint. Distinguish a dated manuscript/preprint from confirmed publication metadata.

Required metadata:
# Paper Summary
Title:
Authors:
Year:
Venue:
DOI:
arXiv:
Paper ID:
Source PDF:
Source SHA256:
PDF pages:
Summary status: SUMMARIZED or PARTIAL
Schema version: 3

## Background

Give only the field context needed to understand the paper. Keep the actual research
motivation in Problem.

## Problem

Use these three exact subsections in this order.

### Research Problem

Explain why the research problem arises and what exact question is studied. Start by
identifying what changed in the object, capability or operating setting that creates
the research need. Then identify what evidence, understanding or capability that
change requires and why; only after that explain the obstacle that makes obtaining it
difficult. Connect this source-supported chain to the research question before giving
operational metrics or optimization objectives.

For executable or environment-dependent artifacts, preserve the source-supported
transition from the generated/executable artifact, through runtime interaction with
its operating environment, to the need for behavioral evidence when that transition
motivates the work. Do not reduce such a problem to generation being fast and
evaluation being expensive. Preserve the authors' causal explanation without forcing
links they do not make.

### Research Significance

Explain only paper-supported stakes, consequences or capabilities that make resolving
the problem matter. Do not turn a stated gap into an independent value judgment.

The earlier schema 3 heading Research Motivation and Significance remains accepted
for already prepared or committed drafts.

### Technical Challenges

Explain why the original problem is difficult. Keep problem property, technical
obstacle and consequence connected. Route-specific obstacles belong in Approach.

## Approach

Use these three exact subsections in this order.

### Existing Approaches and Their Limitations

Describe only obvious or existing approaches the paper discusses and the supported
reason they are insufficient for the required capability. Preserve the actual scope
of each limitation.

### Proposed Method

Start with the solution route and core idea. Then introduce route-specific design
challenges and the important design choices used to realize the route. These are
included only when they help explain the paper; they are not mandatory inventories.

### How the Method Addresses the Challenges

Explain how the retained mechanisms answer the preceding obstacles, limitations and
requirements. Distinguish author rationale, reported support and concise labeled
reconstruction. Do not invent a proof, ablation, alternative or guarantee.

## Main Findings

Select the principal findings and decisive exceptions. For each retained headline
comparison include the metric, comparator and relevant conditions. Prefer explanatory
results to numerical catalogs. Use conditional claim verification only when a subtle
paper-specific issue can change a retained claim.

## Author-Stated Research Contributions

### Introduction

Closely paraphrase explicit contribution statements and give a concise section or
physical PDF-page locator. If absent, say so; label any reconstruction.

### Conclusion

Give the concluding contribution statement with a locator. If it simply restates
Introduction, note that briefly rather than duplicating the list.

## Other Notable Contributions

Include only additional paper-supported artifacts or findings that materially add to
the core summary. Otherwise state that none were separately identified.

## Scope and Limitations

Include only boundaries or evidence gaps that materially affect the core mechanism,
results or their interpretation. Prefer putting an essential qualifier beside the
claim it qualifies. A caveat is worth keeping only when its removal would make a
retained affirmative claim materially false or misleading; do not invent a stronger
hypothetical claim in order to deny it.

## Evidence Notes

Keep only source conflicts or coverage issues that change a core answer. Routine
validation, hash checks and reading logs stay out of final prose.

## Structural Novelty Analysis

For new schema 3 outputs, write one concise paragraph explaining the LLM/AI role and
the decisive reason for the classification, with a compact source locator. Follow it
with exactly one Classification line using one of:

Classification: LLM-structural
Classification: LLM-amplified
Classification: LLM-instantiated
Classification: Unclear

Do not add subsections. Reuse evidence from the core summary and follow
references/structural-analysis.md.

No subsection word counts apply. When the paper lacks a core explanation, say so
briefly rather than filling the schema with speculation. Existing schema 1/2 summaries
remain readable; already prepared schema 2 jobs retain their assigned format; earlier
schema 3 long-form structural drafts remain accepted. Schema upgrades require an
explicit revision.
