# Collection scope and evidence gates

Use this reference when designing or broadening a collection prompt, or when
explaining differences in topical fit between collection runs. This is an
operational screening procedure, not a literature synthesis or research plan.

## Procedure

1. Write the user's target independently of the seeds. Separate the objects in
   scope, the processes in scope, and explicit exclusions. Use seeds to resolve
   terminology, versions and discovery paths; do not require every result to
   cite them or study the same measurement.
2. Translate evaluative language into observable evidence. For methodological
   contributions or substantive analysis, inspect whether the source describes
   and examines a relevant mechanism, or directly analyzes relevant process
   behavior. Do not assess whether its contribution is strong or novel.
3. Search using both object/process terms and observed mechanism terminology.
   For LLM generation and iterative improvement, possible retrieval terms include
   representations, generation/edit operators, recombination, selection,
   retention, evaluation, validation, feedback, history reuse, resource
   allocation and stopping. These are search entrances, not mandatory boxes or
   a cross-paper conceptual taxonomy.
4. Inspect abstracts, then source passages needed to establish the connection.
   Retain a section, figure, table, proposition or passage locator for both the
   mechanism description and its examination; they may be different passages.
   Search extracted text with whitespace-tolerant matching, then inspect the
   surrounding section and PDF page. Do not take the first occurrence of an
   evidence keyword as proof: an abstract or introduction may only announce an
   ablation, and a related-work paragraph may describe another paper. Copy short
   quotes from the inspected passages and verify that each locator and quote
   supports the corresponding screening field. State when only abstract evidence
   is available; inaccessible full text does not prove an absent mechanism or
   analysis.
5. Apply only the three relevance labels. Keep task-transfer-only papers and
   incomplete evidence separate from verified in-scope additions. Explain each
   adjacent item's object/process mismatch instead of silently broadening the
   target to reach the requested count.
6. Preserve all assessments and the selected additions separately. Size bounded
   screening and request budgets for the requested additions, including retries
   and reference expansion. Stop at the verified count or exhausted budget;
   never substitute easier-to-download or weakly connected papers to fill it.

## LLM generation/evolution inclusion checks

- Confirm what is generated or changed: executable programs, algorithms or
  another explicitly permitted candidate object.
- Locate a generation/improvement mechanism together with relevant examination,
  or direct analysis of the process. Evidence may be controlled comparison,
  ablation, theoretical derivation, operator behavior measurements or failure
  analysis. No single evidence format is universally required.
- Distinguish a proposed mechanism from one only mentioned in system design.
  An island archive or feedback loop alone does not establish that the paper
  examines its behavior.
- Do not accept a final task score alone as process evidence. Likewise, a curve
  produced by the discovered optimizer is not automatically a trajectory of the
  program-discovery process; identify which process the axes describe.
- Do not reject all application papers categorically: an application paper may
  contain the required mechanism experiment or process analysis.
- Do not require a new-method claim: empirical or theoretical analysis of an
  existing generation/improvement process can meet the target.
- For a broadened target, do not retain trajectory, diversity, population,
  multi-round evolution or genetic-algorithm requirements from an earlier narrow
  scope unless the user still requests them.

## Extraction-bound evidence verification

1. Save the exact text artifact used for screening before quoting it. Record
   `pdftotext -layout` versus default/raw extraction and the physical PDF page;
   quotations copied from one extraction must not point only to a differently
   ordered extraction. Use the document page tree or per-page extraction for
   physical page numbers rather than counting arbitrary form-feed characters
   inside extracted content.
2. Match whitespace and line-end hyphenation tolerantly, then inspect the located
   section and surrounding text. In two-column papers, a valid sentence may be
   interrupted by the other column. Preserve separately located quote fragments
   with explicit omissions, or a contiguous source excerpt with its layout note;
   do not silently manufacture a contiguous quotation by deleting intervening
   material. Keep the original worker quotation when recording a parent correction.
3. Verify both the mechanism description and its examination. A nearby keyword,
   table heading or introduction promise is not a replacement for the experiment
   passage. If an anchor has several matches, choose by inspected section/page,
   not by its position as the first match or a fixed fraction of the document.
4. Validate a reference edge against its saved parent passage, and resolve the
   child's identity separately using title plus authors or identifiers. If quote
   reconciliation remains uncertain, save an uncommitted edge with its reason;
   do not discard an independently supported work or inflate verified-edge counts.
5. Apply approval restrictions to the specific unexecuted operation and its
   dependent evidence. Do not retry a denied extraction through another mode or
   tool. Already acquired, independently verified screening may remain usable
   when only supplementary reference extraction was blocked; document that
   boundary instead of relabeling the incident as a source-access failure.

## Feedback and control problem screening

1. Record the source's actual problem formulation: what the program observes,
   what it outputs, whether actions change later observations, the evaluation
   horizon and any stated partial observability, delayed feedback or constraints.
   These distinguish a stateful control setting from an isolated function score;
   do not infer them merely from a robotics, traffic or scheduling task name.
2. Distinguish environment control from control of the optimizer or code-search
   process. A programmatic policy maps observations to actions; an online
   meta-controller may change heuristic operators during solution search;
   controllable code refinement may instead govern edits and search memory.
   Preserve these as per-item factual scope notes, not a cross-paper taxonomy.
3. Separate rollout feedback used to revise programs from online LLM inference
   used to choose deployed actions. Record the generated object accurately:
   policy code, reward code, evaluator code and algorithm code are not
   interchangeable, even when all use an evolutionary loop.
4. Locate how the method handles the stated setting and where that handling is
   examined, such as behavior-conditioned edits, visual diagnosis, saved-state
   continuation evaluation, evaluator design or phase-dependent operator updates.
   Do not require those particular mechanisms, and do not exclude a control
   application that directly examines its mechanism merely because it reuses an
   existing evolutionary backbone.
5. Preserve experimental scope limits, such as one control benchmark, a single
   shared-ancestry search lineage or limited transfer pairs. Distinguish matched-
   budget controls from independent search replications; neither a successful
   rollout nor a final score alone establishes the program-search mechanism.

## Reusable prompt wording

Collect sources on LLM-based generation, search and iterative improvement.
Treat supplied seeds as starting points, not topic boundaries. Prioritize the
specified candidate objects; label other objects as adjacent with an explicit
method connection.

Include works that either describe and examine a generation/improvement
mechanism or directly analyze the process with locatable evidence. Mere reuse
of an existing LLM generation/evolution loop on a different task, or a better
final task score alone, is insufficient. Do not require a particular algorithm,
trajectory/diversity metric, multi-round dependence or new-method claim.

For each work preserve the original abstract and sources, and briefly record
its generated object, mechanism or analyzed behavior, evidence locator, and
abstract-only or full-text evidence limitation. Judge only topical or
methodological relationship, not novelty, research value or contribution size.
Save sources, a bibliographic index, all screening assessments, a separate
additions list and an operational manifest. Use explicit run-wide screening and
request budgets and report a shortfall rather than relaxing scope.

## Comparing collection runs

Read both saved target descriptions, run manifests, query ledgers and per-item
relevance reasons before explaining a perceived improvement. Compare a narrow
set of factual workflow differences: inclusion gates, candidate versus selected
counts, discovery paths, evidence locators and acquisition constraints. Inspect
representative same-work decisions rather than treating a larger RELEVANT
fraction as proof of better screening.

Keep topical fit separate from research merit and download completeness. Note
when query-count definitions differ, and do not present label counts as measured
precision or causal effects. Distinguish documented workflow differences from
plausible explanations; do not infer model changes, hidden settings or a single
cause from collection outputs alone.
