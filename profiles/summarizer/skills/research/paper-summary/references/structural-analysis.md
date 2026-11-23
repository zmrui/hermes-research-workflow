# Required paper-local Structural Novelty Analysis

Use only the assigned paper. Reuse evidence already collected for the core questions;
follow up only when an unresolved passage would change the causal interpretation.
Do not perform a second full reading, literature search or novelty/value judgment.
One concise paragraph per subsection normally suffices; no fixed minimum length.

Reconstruct: AI/workload property → structural change → weakened assumption →
technical problem → insufficient mechanism → proposed response. Distinguish explicit
author statements, reported findings and labeled summarizer reconstruction. Preserve
scope, and state unsupported links rather than inventing them. Use existing evidence
locators, not a second provenance system.

1. **Underlying Problem.** What technical problem remains without AI terminology
   (scheduling, search, evaluation, state management, etc.)? A pre-existing general
   problem does not diminish a paper's contribution.
2. **LLM/AI-Specific Structural Property.** What technically consequential workload
   property does this paper identify? Popularity or “large models” alone is not
   enough. Derive the property from the paper, not a serving-specific checklist.
3. **Broken or Weakened Prior Assumption.** State the prior assumption, change and
   consequence where supported. Label a reconstructed assumption as interpretation;
   if the paper does not establish one, say so.
4. **Resulting Research Problem.** Explain how that change creates, amplifies or
   re-instantiates the underlying problem. Preserve the causal link, not just nouns.
5. **Why Existing Approaches Are Insufficient.** Separate a mechanistic omission
   from measured underperformance and unsupported author assertion. Poor benchmark
   results alone do not establish structural insufficiency. Refer briefly to the
   relevant core-summary argument rather than duplicating it.
6. **New Mechanism or Design Change.** Identify what actually changes: abstraction,
   architecture, state, coordination, feedback, formulation, objective, heuristic,
   solver or tuning. Explain its relation to the identified challenge.
7. **Remove-LLM Counterfactual.** Remove the technical property, not the literal word
   LLM. Explain what stays fixed and what changes, then classify with reasoning:
   - **LLM-structural:** formulation, constraints, interactions or required mechanism
     materially depend on the property. This does not assert historical uniqueness.
   - **LLM-amplified:** an existing problem's scale, dominance, operating assumptions
     or coupling changes enough to motivate a materially different mechanism. This
     is not a lesser research category.
   - **LLM-instantiated:** paper-local evidence supports largely unchanged assumptions,
     formulation and mechanism applied to AI. Do not infer this from the general
     problem having existed before or merely from missing evidence.
   - **Unclear:** insufficient paper-local support to distinguish the categories,
     including when the counterfactual is inapplicable. Name the missing link.

A supported mechanism-level reconstruction does not require an experiment replacing
LLMs, proof of AI-exclusive history or failure of every conventional method. Conversely,
architectural replaceability does not prove equal performance. Do not equate a
whole-system gain with causal ablation. Unclear is a valid result, not a reason to
keep investigating peripheral material. It does not by itself make coverage PARTIAL.

The classification assesses the paper's established causal chain; it never establishes
“first work”, literature-level novelty, importance, quality or publishability.
