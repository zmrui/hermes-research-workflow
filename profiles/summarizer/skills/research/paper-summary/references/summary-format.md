# Summary format, schema 3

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
Schema version: 3
```

## Background
Brief field context needed to understand the paper. Keep the research motivation
in Problem rather than substituting generic context or a defensive disclaimer for it.

## Problem
Use these three exact subsections in order. Distinguish the research question from
its operational metric or optimization formulation.

### Research Problem
What is being studied or solved, and what motivates this question? Preserve the
paper's motivating situation, unmet need or scientific gap, then its research
object, goal and necessary scope. Connect motivation to the question before its
operational formulation; do not reduce this subsection to an optimization target.
Preserve the connected motivation chain established by the source: prior focus or
conditions → emerging need → obstacle → research question. Keep its explanatory
links together in Research Problem; related nouns scattered across headings are
not sufficient. A brief recap of context is allowed when needed for continuity.
This is a reading/checking pattern, not four mandatory slots: retain only links
the authors establish, and do not invent a historical shift or causal bridge.

### Research Significance
Why does addressing this problem matter, according to the paper? Explain the
supported consequences or stakes: what capability, scientific understanding or
practical outcome depends on resolving it, or what is lost if it remains unresolved.
Do not repeat the problem's origin, goal, cost breakdown or method description.
Importance is not novelty or venue prestige. Do not independently judge value,
invoke field popularity, or invent benefits. If significance is not explained,
say so briefly rather than inferring it merely from a stated gap.

New outputs use Research Significance. The previous schema 3 heading Research
Motivation and Significance remains accepted for existing/prepared drafts; this
wording refinement alone does not invalidate completed work.

### Technical Challenges
Why is the original research problem difficult, without presupposing the proposed
solution? Preserve problem property → technical obstacle and its consequences.
Retain essential stage/workload scope and expensive feedback. Do not compress a
causal explanation into “large and difficult.” Obstacles introduced by choosing a
particular solution route are design challenges; explain them with that route in
Proposed Method, not as inherent difficulties every solution must face.

## Approach
Use these three exact subsections in order. Connect the method to Problem without
repeating the full challenge description in each subsection.

### Existing Approaches and Their Limitations
Which obvious or existing approaches does the paper discuss, and why are they
insufficient? Preserve affected approach → reason → required capability, including
the precise stage/objective of the limitation. Never invent a failed baseline.

### Proposed Method
Describe the authors' core idea, main components and how they operate. Introduce
the solution route before its design challenges: obstacles to realizing that route.
Then describe the design choices: mechanisms the authors select to address them.
Use dependency order rather than blindly following the paper's section order.
A challenge requiring an unexplained method-specific concept usually belongs here,
after that concept is introduced. No additional fixed subheadings are required.

### How the Method Addresses the Challenges
Explain how the mechanisms address the preceding obstacles and limitations.
Distinguish author rationale, reported supporting evidence and concise labeled
reconstruction. Explain the paper-supported rationale for the design choices and
how resolving design challenges serves the original problem. Do not repeat the
whole method. Do not invent a guarantee, proof or ablation.

Technical challenges, design challenges and design choices need not all be present.
Do not invent alternatives, design obstacles or selection rationales. An unexplained
choice may simply be described; note missing rationale only when it affects a core
answer. Ordinary implementation details are not automatically summary-worthy choices.

There are no subsection word counts or mandatory numbers of claims. When the
paper does not explain a motivation, limitation or mechanism link, say so briefly;
do not guess merely to fill a heading. Each argument has one main location;
short connections suffice elsewhere. Prefer precise claims to appended disclaimers.
Retain a contrast or negative statement when it explains a need, an approach's
failure, a mechanism or an essential boundary. Otherwise describe the object or
method positively and omit hypothetical exclusions. Judge the statement's role,
not its keywords: negation is not forbidden. Narrow an overbroad claim itself;
append a caveat only when rewriting cannot preserve a material distinction.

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
Required, but now only a concise LLM/AI role assessment: one paragraph explaining
its role and the decisive reason for the classification, with a compact source
locator, followed by exactly one `Classification:` line. No subsection headings or
word count. Reuse prior evidence; do not repeat Problem or Approach. Follow
structural-analysis.md for the four labels and attribution rules.

Keep the top-level heading for compatibility. Earlier schema 3 long-form drafts
remain accepted; already prepared schema 2 jobs retain their seven subsections.
New summaries use schema 3. Existing schema 1/2 summaries remain readable and
unchanged completed sources remain skipped. Only explicit requested revisions
upgrade them through the existing helper; preserve valid content and coverage limits.
Already prepared schema 2 jobs may finish under their assigned schema.
