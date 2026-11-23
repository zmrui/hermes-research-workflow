# Scholarly API discovery

Search published journal/conference records first through Crossref, OpenAlex and
Semantic Scholar; use arXiv as an additional discovery/version source. This is a
publication-status preference, never a research-value or quality score. API record
types and DOI existence do not establish peer review. The helper keeps
`peer_review_status=unverified`; confirm a venue's review process from factual
evidence before explicitly calling a particular article peer-reviewed. Editorials,
corrections, abstracts and proceedings front matter need individual screening.
When review status can be verified, retain its source and prioritize those
topically related records over unverified publication candidates and preprints.
Do not exclude a relevant item solely because review status is unknown.

## Equal-priority venues and official public PDFs

IEEE, ACM, USENIX, AAAI, ICML, ICLR, NeurIPS/NIPS and ACL/ACL Anthology
(aclanthology.org) are in the same discovery priority tier for topically related work. Include OSDI and NSDI under USENIX;
search NeurIPS, its historical name NIPS, and the full conference name. This is
source coverage, not a paper-quality ranking. Let the target and user scope
allocate queries; do not impose equal numeric quotas or restrict the collector
exclusively to these sources. Lack of a PDF must not reduce their planned query
allocation, coverage or topical-relevance labels. Metadata-only works remain
valid collected records; do not optimize source selection for download counts.

The helper's `--publisher both` is an IEEE/ACM selector, not an all-venues mode.
Use `--publisher any` (the default), venue-specific query terms, citation links
and official proceedings to cover USENIX, the four AI conferences and ACL Anthology. API/DOI
coverage can be incomplete: keep verified title, authors, venue/year and stable
publication URL for records without a DOI, rather than downgrading or omitting
those venues or inventing identifiers.

Official discovery/download entry points:

| Source | Official starting point | Paper/version checks |
| --- | --- | --- |
| USENIX, including OSDI/NSDI | https://www.usenix.org/conferences and each event's technical-sessions/presentation pages | Follow the individual Paper/PDF link; a slides/video/full-proceedings link is a different artifact. Check release/access for that event. |
| AAAI | https://ojs.aaai.org/index.php/AAAI and https://aaai.org/ | Follow the published article's PDF link; retain year, track and article metadata. An access block is not evidence of no public version. |
| ICML | https://icml.cc/ and https://proceedings.mlr.press/ | Find the correct ICML volume and individual PMLR paper page; not every PMLR volume is ICML. |
| ICLR | https://iclr.cc/ and the conference's official OpenReview proceedings group | Confirm acceptance/decision, year and track before treating an OpenReview submission as a published ICLR paper. Follow its actual public PDF link. |
| NeurIPS / historical NIPS | https://proceedings.neurips.cc/ (including historical papers.nips.cc links) and https://neurips.cc/ | Verify individual proceedings membership, year and track; workshop material must be labeled separately. |
| ACL / ACL Anthology | https://aclanthology.org/ and individual Anthology paper/volume pages | Follow the actual Paper/PDF link, not checklist/supplement/slides links. Preserve Anthology ID, actual publisher, venue, year and track (e.g. ACL, EMNLP, NAACL, EACL, Findings or TACL); hosting does not make every record an ACL main-conference paper. |

For these official-source rows, a publicly exposed paper PDF is a direct
acquisition method: use the existing terminal/browser/download tools to retrieve
it without requiring a separate public download API. Follow a PDF href or
citation_pdf_url actually supplied by the official page; do not guess paper IDs,
URL hashes or endpoints. Confirm public access and permitted retrieval, obey
normal request limits and access controls, and do not bypass bot challenges,
login requirements or embargoes. Prefer an available official published PDF over
an arXiv version. If access is currently blocked, retain metadata and the exact
access error, and try a verified permitted alternative within the run budget.

For ACL Anthology, use the individual official paper page and its actual public
PDF href or citation_pdf_url. Direct download is allowed when that link is usable;
no separate PDF API or API-provided download candidate is required. Retain the
Anthology ID and any DOI, use existing `acl:<Anthology-ID>` record IDs where that
convention is already present, and deduplicate against the same work discovered
through other APIs. Preserve actual publication/track metadata; Findings,
workshops, main-conference papers and supporting checklists are distinct source
roles, not interchangeable labels. Missing DOI or API coverage does not lower
ACL Anthology's discovery priority.

The helper's `metadata_only` or empty `public_pdf_candidates` describes its API
response, not a prohibition on retrieving an official public conference PDF.
After the agent finds and validates such a PDF, update the existing acquisition
fields/artifacts to saved without changing the topical-relevance label.

Record source landing page, actual requested/resolved PDF URLs, venue/year/track,
version, local path, retrieval time and SHA256 under the existing schema. Validate
PDF bytes, title/authors, completeness and usable text. Do not count slides,
posters, supplements or whole proceedings as an individual main paper. Discovery
of a public URL alone is not a saved PDF; mark retrieval saved only after actual
successful acquisition and validation. Explicit user metadata-only requests still
suppress downloads. The IEEE/ACM-specific download-interface rule below remains
scoped to IEEE/ACM; do not apply it to these official public PDF repositories.

## Commands

The bundled helper uses only Python's standard library. No package installation
or change to the working search/browser configuration is required.

```bash
python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  'LLM inference scheduling' --max-per-api 5 --request-budget 8 \
  --output-dir /absolute/collection/metadata/runs/RUN/api-query-01
```

The default provider order is `crossref,openalex,semantic-scholar,arxiv`. One call
searches all four, within its explicit HTTP request budget. `--publisher ieee`,
`--publisher acm`, or `--publisher both` targets those publishers. Crossref uses
their common DOI prefixes, 10.1109 and 10.1145; this is not an exhaustive guarantee
of every legacy/co-published work. Other API results are scoped using available
DOI/publisher evidence; nonmatching or unidentified publisher records remain in
`outside-publisher-scope.jsonl` and raw responses for follow-up, not rejection.

For a known DOI, fill gaps and obtain abstracts from independent metadata APIs:

```bash
python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --doi '10.1109/CVPR.2016.90' \
  --providers crossref,openalex,semantic-scholar --request-budget 3 \
  --output-dir /absolute/collection/metadata/runs/RUN/doi-query-01
```

`--providers` accepts a comma-separated subset. DOI lookup does not invent an
arXiv DOI-search field: resolve an arXiv ID/title from verified returned metadata,
then use the retained arXiv helper if needed. Search uses Crossref journal/article
and proceedings/article filters, OpenAlex's published-primary-location filter,
Semantic Scholar bulk search with journal/conference types, and arXiv's Atom API.
These filters narrow discovery; they do not certify peer review or relevance.

Use a NEW output directory for each query; existing directories are refused to
preserve provenance. A provider error does not prevent attempts through the other
providers. Transient API failures use the bounded retry policy below; no
automatic keyword-search pagination is introduced. Known-ID batch input is
chunked explicitly. Preserve errors and Retry-After; defer exhausted providers
and continue through other providers within the remaining request budget.
Space separate arXiv invocations by at least 3 seconds. Optional existing process
environment variables are `SEMANTIC_SCHOLAR_API_KEY` (or `S2_API_KEY`),
`OPENALEX_API_KEY`, and `CROSSREF_MAILTO`. Do not invent contact details, expose
credentials, or register an account automatically. Keys are sent in headers.

## Semantic Scholar batch lookup for known IDs

Bulk keyword search (`GET /paper/search/bulk`) discovers candidates; batch
lookup resolves known IDs and is a separate operation. For multiple known IDs,
prefer batch lookup over repeated single-paper/single-author requests. It does
not search for unspecified papers or establish a citation relationship.

```bash
python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --batch-ids /absolute/run/paper-ids.json --batch-kind paper \
  --request-budget 2 --output-dir /absolute/run/paper-batch-01

python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --batch-ids /absolute/run/author-ids.json --batch-kind author \
  --request-budget 2 --output-dir /absolute/run/author-batch-01
```

Input is a JSON array of strings, `{"ids": [...]}`, or one known ID per line.
Paper IDs may be Semantic Scholar IDs or documented external identifiers, for
example `["DOI:10.1109/CVPR.2016.90", "ARXIV:1706.03762"]`. Bare DOIs/DOI
resolver URLs are normalized to DOI-prefixed IDs. Use known numeric Semantic
Scholar author IDs for author mode, for example `["1741101", "1780531"]`, not
names or guessed IDs. Input duplicates are removed while retaining order.

The helper uses `POST https://api.semanticscholar.org/graph/v1/paper/batch`
(up to 500 IDs/request) or `/author/batch` (up to 1,000 IDs/request). The body is
`{"ids": [...]}`; `fields` is a comma-separated QUERY parameter, not part of the
body. Lists are split automatically at those limits, with optional smaller
`--batch-size`. Without an explicit `--providers`, batch mode selects Semantic Scholar. Other
provider-specific batch lookups are described below. Each batch invocation uses
exactly one provider; do not add publisher filters, which could discard IDs
needing resolution. `--max-per-api` does not
truncate known-ID batch results. Existing keyword search and single-DOI modes
remain available; neither is implicitly converted into a large batch.

A batch POST counts as one HTTP request, not one request per ID. Each returned
work still counts separately if later screened for relevance, so preserve the
collection's candidate budget. The API limits responses to 10 MB; reduce batch
size/fields if a request is too large rather than silently dropping IDs. The
helper requests bibliographic fields/abstracts for papers and identity fields
(name, URL, affiliations) for authors, without h-index/citation-based ranking.

`batch-results.jsonl` maps each unique submitted ID to `matched`, `not_found`,
`unresolved`, `unavailable` or `queued`, with raw evidence. Null results are
preserved as unresolved-at-provider (`not_found`), never fabricated records or
relevance rejections. Response-length/type mismatches are not positionally
assigned to the wrong input IDs. Request bodies, methods, timestamps and raw
responses are retained in the existing request ledger. Authentication headers
are never persisted. On 401/403, or after transient retry exhaustion (including
429), the failed chunk is recorded unavailable and later chunks queued; do not
turn that into hundreds of single-ID retries.
Budget-exhausted chunks are queued without pretending they were queried.

Paper batches write normalized `api-records.jsonl` and preserve the same metadata
and access policy as other searches. Author batches write `api-authors.jsonl`;
author identities are discovery aids, not collected papers and must not enter
the paper index or paper counts. `api-manifest.json` includes batch size, input
and unique-ID counts, per-ID outcome counts, actual requests and output path.
Use other providers or an explicit later retry for missing/unavailable paper
metadata, within budget. Publication priorities, official public PDF download
rules, IEEE/ACM arXiv fallback and topical-relevance labels remain unchanged.

Primary specification: https://api.semanticscholar.org/graph/v1/swagger.json
Tutorial: https://webflow.semanticscholar.org/product/api/tutorial

## Crossref, OpenAlex and arXiv known-ID batch lookups

All four providers support multi-ID metadata retrieval, using different wire
formats. These three use GET list queries, not Semantic Scholar-style POST
endpoints. Choose exactly one provider per batch invocation. The default remains
Semantic Scholar, preserving existing commands. Whole requests follow the
bounded retry policy below; no automatic provider fan-out or per-ID retry loops
are introduced.

| `--providers` | `--batch-kind` and accepted IDs | Query mechanism | Chunk cap |
| --- | --- | --- | --- |
| `crossref` | `paper`: DOI, `DOI:` form, DOI URL | `/works?filter=doi:DOI1,doi:DOI2&rows=N` (repeated DOI filters OR together) | 50 locally chosen for URL size/load; not an official batch maximum |
| `openalex` | `paper`: DOI or W ID/URL; `author`: A ID/URL or ORCID/ORCID URL | `/works` or `/authors`, one `doi:`, `ids.openalex:` or `orcid:` filter with pipe-separated values; `per_page=100` | 100 values per OR filter, per official documentation |
| `arxiv` | `paper`: known modern/legacy arXiv IDs, optionally versioned, `ARXIV:` form or abs/PDF URL | `/api/query?id_list=ID1,ID2&max_results=N`; no keyword filter | 100 locally chosen for GET URL size/load; not an official ID-list maximum |

```bash
python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --providers crossref --batch-ids /absolute/run/dois.json \
  --request-budget 2 --output-dir /absolute/run/crossref-batch-01

python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --providers openalex --batch-ids /absolute/run/dois-or-work-ids.json \
  --request-budget 2 --output-dir /absolute/run/openalex-batch-01

python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --providers arxiv --batch-ids /absolute/run/arxiv-ids.json \
  --request-budget 2 --output-dir /absolute/run/arxiv-batch-01

python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --providers openalex --batch-kind author --batch-ids /absolute/run/author-ids.json \
  --request-budget 2 --output-dir /absolute/run/openalex-author-batch-01
```

Input file formats, output files, request budgets and per-ID statuses follow the
batch conventions above. `--batch-size` can lower each cap. GET batches split
further to keep encoded URLs within a conservative 7,000-character ceiling.
OpenAlex mixed DOI/W inputs are grouped into separate requests; ORCID/A inputs
likewise, because OR does not span different filter attributes. Each group/chunk
uses one HTTP request. Unsupported provider/ID combinations are rejected before
network access. arXiv has no author-ID batch mode and does not turn DOIs into
unverified arXiv IDs. Crossref batch rejects comma-containing DOIs to avoid filter
ambiguity; use the existing single `--doi` lookup for those. OpenAlex quotes
comma-containing DOIs and rejects quote/pipe-containing DOIs in this mode.

Results are joined by exact normalized DOI/ID, never by returned list position.
Missing results on a complete response are `not_found` at that provider, not
relevance rejections or proof of global nonexistence. Merged/aliased IDs are not
guessed from neighboring results: retain the raw evidence and resolve them with
an explicit later lookup if necessary. Duplicate matches or incomplete responses
that prevent reliable ID matching are recorded unavailable rather than assigned
to the wrong input. Failed chunks are atomic: no half-normalized success records.
API error feeds are failures, not empty successful arXiv lookups. arXiv versions
are checked when supplied and retained with provenance; preprints stay preprints.

Preserve existing `api-records.jsonl`, `api-authors.jsonl`, `batch-results.jsonl`,
`api-manifest.json`, request ledger and raw response conventions. Author records
stay separate from paper counts. Budget exhaustion queues remaining chunks;
401/403 or exhausted transient retries defer remaining chunks without single-ID retries. Pace arXiv calls
by at least three seconds, including separate invocations. Returned public PDF
links are candidates only: this helper still downloads no PDF. Existing source
priorities, permitted acquisition and IEEE/ACM arXiv fallback are unchanged.

Official references checked 2026-10-31:
- Crossref DOI filters: https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-filters/
- Crossref repeated-filter OR semantics (legacy documentation, verified against current API): https://github.com/CrossRef/rest-api-doc#multiple-filters
- OpenAlex OR limits: https://help.openalex.org/api/filtering/
- OpenAlex multi-ID retrieval: https://help.openalex.org/api/get-single-entities/
- arXiv `id_list`: https://info.arxiv.org/help/api/user-manual.html

## Bounded retries and backoff (all four APIs)

The shared HTTP client applies this policy to keyword search, single-DOI lookup,
and every paper/author batch request. `--max-retries` defaults to 9 and accepts
0..9 (0 disables automatic retries). The base delays after consecutive failures
are exactly `1, 2, 4, 8, 16, 30, 30, 60, 60` seconds, without jitter. Nine retries
means at most ten HTTP attempts including the initial request, subject to budget.

Counters are per provider within one helper invocation, shared across its
endpoints/chunks and independent of other providers. A completed successful HTTP
request resets that provider's consecutive-failure counter to zero; the next
failure starts at the first delay. An HTTP 200 response with null lookup results
is a successful transport, not a reason to retry missing papers. JSON/XML parsing,
ID alignment and local file errors are handled separately, without blind network
retries. Counters are not persisted across separate helper processes.

Retry transient HTTP 408, 429, 500, 502, 503, 504 and transport failures (timeouts,
connection/DNS errors, incomplete HTTP reads). Do not retry ordinary permanent
400/401/403/404 errors or redirects to work around invalid IDs, authentication,
access controls or blocked destinations. On 401/403 defer the provider for the
rest of the invocation. After the retry limit, likewise defer that provider;
batch mode records the failed chunk unavailable and unvisited chunks queued.
Other providers can still run within the remaining HTTP budget.

Use the larger of the base delay, a valid server `Retry-After` (seconds or HTTP
date), and the provider's existing minimum request interval (3.1 seconds for
arXiv, 1.1 seconds for the other providers). Thus arXiv may wait longer than the
first one/two-second base delays. Longer waits are split into at most 60-second
sleep intervals. Do not retry earlier than requested by the server or bypass
rate limits by changing identity or splitting a failed batch into single IDs.

Every attempt, including retries, consumes one `--request-budget` slot. If no
slot remains, stop without an unnecessary sleep or extra request. For one batch
to have room for all nine retries, reserve at least ten HTTP slots, for example:

```bash
python ${HERMES_SKILL_DIR}/scripts/search_scholarly.py \
  --providers crossref --batch-ids /absolute/run/dois.json \
  --max-retries 9 --request-budget 12 --output-dir /absolute/run/batch-with-retries
```

Each actual attempt has its own raw response/error path and request ledger
entry with attempt number, consecutive failures, retry status and scheduled base/
effective delay when applicable. The failure is written before waiting, so an
interruption retains evidence. Progress messages go to stderr. Manifests include
configured retry limit and delay sequence; actual request counts include retries.
Retries repeat the same method, endpoint, query and batch body. Never persist
authentication headers. Keep this API retry policy separate from publisher/PDF
acquisition rules; it does not authorize restricted-site downloads.

## Integrate results into the existing collection

- `requests.jsonl` records actual request URLs, UTC times, HTTP outcomes and raw
  response paths. Every HTTP request counts against the collection's query budget;
  this includes retries and multiple Crossref type/publisher requests. Use `--request-budget`
  to reserve room for citation/reference expansion. Unvisited paths are not queries.
- `api-records.jsonl` contains capped, DOI-deduplicated metadata leads. It is NOT
  the authoritative index and has no relevance `status` until the parent screens
  the item. Keep the existing three relevance labels and incremental-index rules.
- `api-manifest.json` records raw metadata leads, normalized record count, actual
  HTTP requests, skipped providers and errors. Counts are not screened-paper counts.
  Raw responses preserve leads beyond `--max-per-api`; queue them, do not silently
  report them all as screened or unique papers.
- Match identifiers and check title/author/version conflicts before merging with
  the existing index. The helper merges exact normalized DOIs, or base arXiv IDs
  when no DOI is present, never title similarity alone. Do not combine different
  DOIs merely because their titles match; preserve version relationships instead.
- `abstract` is source text from API metadata, not a generated paper summary.
  `abstract_sources` retain attribution. Missing abstracts stay null and can be
  enriched by exact DOI lookup; never invent or reconstruct one from model memory.
  For IEEE/ACM candidates missing an abstract, try an exact DOI lookup through
  other available metadata APIs within the remaining run budget before declaring
  it unavailable. If the budget is exhausted, queue enrichment and distinguish
  "not retrieved yet" from "absent in all queried API records".
- Optional fields `publication_stage`, `peer_review_status`, `publication_evidence`,
  `metadata_sources`, `abstract_sources`, `download_policy` and
  `public_pdf_candidates` supplement the current schema; no migration is needed.
  Publication-stage ordering is not a value assessment. Preserve conflicting
  metadata in raw records; inspect `title_variants` before resolving identity.

## IEEE / ACM acquisition boundary

The helper fetches METADATA ONLY from the four API domains; it never resolves a
DOI to the publisher site, scrapes IEEE Xplore/ACM DL or downloads any PDF.

For IEEE/ACM discoveries, use metadata-only output unless a documented, publicly
available download interface actually supplies the full text and access is
permitted. A DOI, landing page, subscription, generic Crossref `link`, or OA flag
alone is not a download API. Never construct Xplore stamp/getPDF or ACM doi/pdf
URLs, bypass restrictions, or request credentials to overcome this boundary.

API-supplied OA PDF locations outside publisher domains (for example an arXiv
version) are retained as `public_pdf_candidates`, always requiring verification
of identity/version, public access and permitted automated retrieval. They are
not successful acquisitions. IEEE, Computer Society and ACM site PDF URLs are
excluded from those candidates; publisher download APIs require separate verified
documentation/authorization rather than treating an ordinary website as an API.

### Required arXiv fallback for unavailable IEEE/ACM full text

When an IEEE/ACM work has no usable permitted public full-text method, trigger
this per-work lookup before treating metadata-only as the final acquisition
outcome. A publisher access restriction is sufficient to trigger it; do not
probe or scrape restricted PDF endpoints first. The agent orchestrates these
steps using the existing helpers; `search_scholarly.py` itself remains a
metadata-only client, not a PDF downloader.

1. Inspect returned identifiers and version links. If a verified arXiv ID is
   available, query that ID; otherwise search arXiv using the exact title, then
   title plus author surname(s) or a distinctive title phrase with authors if
   needed. Use the existing `search_arxiv.py` helper (`--id`, `--author`) or
   `search_scholarly.py --providers arxiv --publisher any`. Do NOT keep
   `--publisher ieee/acm/both` on fallback queries: a matching preprint may omit
   the publisher and published DOI. Use returned metadata, never a guessed ID.
2. Check title together with author overlap and available DOI, journal reference,
   venue/year or abstract evidence. Same-title/different-author candidates must
   not be merged. Changed titles require positive evidence linking the versions;
   otherwise retain an unresolved candidate, not a confirmed match. Inspect
   opening-page metadata of any acquired PDF under the existing identity rules.
3. If a matching public arXiv version is verified, use its API-returned PDF link
   and existing acquisition/validation tools. Retain the formal IEEE/ACM title,
   DOI, venue and verified publication/review information. Attach the arXiv ID,
   version, actual download URL, local path and hash through `related_versions`
   and/or `artifacts`. Label the saved source as an arXiv/preprint version; never
   imply it is the identical publisher PDF or that every preprint revision was
   peer-reviewed. Do not count the linked preprint as a second distinct work.
4. If no match is found within a bounded lookup, keep the formal record, DOI and
   available public abstract. Do not fabricate an abstract or downgrade relevance.
   If matched but download fails, keep the match/version evidence and acquisition
   error separately from a no-match result.
5. Save a per-work `arxiv-fallback.jsonl` event in the current run directory with
   parent DOI/record ID, actual queries/IDs, UTC times, source/raw-result paths,
   identity evidence and outcome: `matched`, `no_match`, `unresolved`,
   `unavailable` or `queued`. These are lookup outcomes, not new relevance labels.
   Count actual requests in the existing query ledger/run budget. Reserve lookup
   capacity while planning; if capacity is exhausted or the API is rate-limited,
   persist the pending path and reason for continuation, rather than claiming
   the paper has no arXiv version. Reuse saved matches and unchanged completed
   lookups; retry queued/unavailable paths, new version evidence or explicit
   refresh requests without repeatedly executing identical completed queries.

An explicit user request for metadata-only collection suppresses full-text
acquisition and this full-text-recovery lookup. Otherwise this fallback is
mandatory for unavailable IEEE/ACM full text, regardless of its topical relevance
label; execution remains bounded by the user's run budget.

When no such retrieval method or verified arXiv alternative is available after
that lookup (or while an explicitly recorded lookup remains pending), store normal bibliographic metadata
with `retrieval_status=metadata_only`, null `local_path`/`sha256`, the DOI resolver
link and any publicly supplied abstract with its source. In the human-facing
IEEE/ACM metadata list show title, DOI link and available abstract, or explicitly
"Abstract unavailable from queried public APIs". Do not present inaccessible PDF
links, fabricate abstracts, or count metadata-only records as download failures.
If the user asks for metadata only, do not acquire even an available public PDF.

## Primary documentation

- Crossref: https://www.crossref.org/documentation/retrieve-metadata/rest-api/
- Semantic Scholar: https://webflow.semanticscholar.org/product/api/tutorial
- OpenAlex: https://help.openalex.org/api/
- arXiv: https://info.arxiv.org/help/api/user-manual.html

Official-source references checked for this routing:

- USENIX OSDI public paper example: https://www.usenix.org/conference/osdi24/presentation/zhong-yinmin
- USENIX NSDI proceedings availability: https://www.usenix.org/conference/nsdi26
- ICML/PMLR public paper example: https://proceedings.mlr.press/v37/ioffe15.html
- ICLR official paper list and OpenReview proceedings link: https://iclr.cc/virtual/2025/papers.html
- NeurIPS/NIPS proceedings archive: https://proceedings.neurips.cc/
- AAAI official proceedings: https://ojs.aaai.org/index.php/AAAI

- ACL Anthology official library: https://aclanthology.org/
- ACL Anthology public paper/PDF example: https://aclanthology.org/2026.findings-acl.1252/
