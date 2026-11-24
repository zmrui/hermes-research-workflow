# Coordinator contract: Sol control plane, Terra content plane

This workflow separates orchestration from paper interpretation.

## Model roles

- The parent summarizer session is the coordinator. Keep it on Sol for long-running
  planning, state recovery, dispatch, deduplication and publication.
- Delegated leaf readers use the configured delegation model (Terra). They own paper
  reading, research-argument reconstruction and summary wording.
- Keep delegation flat. Readers do not schedule other readers.

Terra is the semantic author of each paper summary. Sol is the control plane.

## Reader-owned content

A completed reader draft is the publication candidate. The coordinator must preserve
its content and wording. It does not rewrite, polish, condense, expand, reframe or add
defensive caveats, limitations, qualifiers, significance claims, contribution claims
or alternative interpretation.

The ordinary success path is:

reader draft -> identity/schema/status checks -> exact-byte commit.

A stronger coordinator model is not permission to perform a second editorial pass.

## Coordinator responsibilities

The coordinator owns only control-plane work:

- freeze and reconcile the authorized source inventory;
- prepare jobs and reader packets;
- dispatch and track reader assignments;
- recover run state after interruption or compaction;
- deduplicate completion events;
- verify source identity, prepared hash, assigned draft path and status;
- run deterministic schema/format validation;
- preserve SUMMARIZED/PARTIAL/FAILED semantics;
- commit serially, save receipts and reconcile manifest state;
- continue authorized waves and report final status.

The coordinator may inspect content only to resolve a concrete publication blocker.
It does not proactively reread the paper or search for opportunities to improve the
reader draft.

## Material blockers and repair

Content repair is reader-owned. If a material blocker prevents publication, the
coordinator must not edit the draft. Delegate a focused repair back to the configured
reader model with:

1. the current draft;
2. the exact blocker;
3. the smallest source passage or validation evidence needed to resolve it; and
4. an instruction to preserve unaffected text.

Only the returned reader revision may change summary prose.

Material blockers include missing/malformed required schema, reader-reported missing
essential evidence, a concrete source conflict affecting a retained headline claim,
a materially missing required reasoning link, or an explicit user revision request.

Style preferences, hypothetical reviewer objections, possible extra caveats, stronger
boundary statements and opportunities to make prose "safer" are not blockers.

## Revision gates

Existing revision-publication review objects remain compatibility metadata. They
record publication eligibility of the reader-owned revision; they do not authorize
Sol to rewrite content. A substantive correction must first produce a new reader-owned
draft, then the coordinator validates and publishes that draft.
