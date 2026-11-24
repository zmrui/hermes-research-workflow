# Concise LLM/AI role assessment

Keep the existing `## Structural Novelty Analysis` heading for compatibility.
For new schema 3 outputs, write one concise paragraph and one Classification line,
with no subsections or fixed word count. Reuse the paper evidence already read.

Explain only what role LLM/AI plays (e.g. generator, workload, evaluator or mechanism),
and whether removing the relevant technical property would materially change the
problem/mechanism or mainly its scale or operating regime. State the analysis level
when needed to avoid confusing a replaceable generator with an AI-dependent mechanism.
Give the decisive reason and a compact section/page locator. Do not repeat the
Problem, challenges, prior methods or full method description. This is a short
paper-local judgment, not another causal-chain reconstruction or literature review.

Use exactly one classification:
- LLM-structural: the formulation, constraints, interactions or mechanism materially
  depend on the identified AI/workload property.
- LLM-amplified: an existing problem's scale, dominance or coupling changes enough
  to motivate a materially different mechanism.
- LLM-instantiated: the paper supports largely unchanged assumptions, formulation
  and mechanism applied to an AI workload.
- Unclear: evidence is insufficient or the counterfactual is inapplicable; name the
  decisive gap briefly. Missing evidence alone does not imply LLM-instantiated.

Format: `Classification: <one of the above>`.
Distinguish author claims from concise summarizer interpretation where needed.
Do not infer historical novelty, quality or importance. Do not assume a replaceable
LLM implies equal performance, or that a general problem predating AI rules out
LLM-amplified. Preserve only material uncertainty; avoid defensive disclaimers.
No extra search, exhaustive reading, new provenance system or separate analysis agent.

Already prepared schema 2 jobs retain their seven-subsection format. Earlier schema
3 seven-subsection drafts remain accepted, but new schema 3 drafts use the short form.
