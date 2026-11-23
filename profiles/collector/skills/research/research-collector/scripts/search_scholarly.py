#!/usr/bin/env python3
"""Bounded metadata discovery through Crossref, OpenAlex, Semantic Scholar and arXiv."""
import argparse
import datetime as dt
import html
import http.client
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import shlex
import sys
import time
import urllib.error
import urllib.parse as url
import urllib.request
import xml.etree.ElementTree as ET

PROVIDERS = ('crossref', 'openalex', 'semantic-scholar', 'arxiv')
HOSTS = {'api.crossref.org', 'api.openalex.org', 'api.semanticscholar.org', 'export.arxiv.org'}
PREFIXES = {'ieee': '10.1109', 'acm': '10.1145'}
S2_FIELDS = 'title,authors,year,abstract,venue,publicationTypes,externalIds,url,openAccessPdf'
S2_AUTHOR_FIELDS = 'name,url,affiliations'
BATCH_LIMITS = {'paper': 500, 'author': 1000}
# Conservative GET chunk caps, not provider-advertised hard limits (OpenAlex OR max is 100).
GET_BATCH_LIMITS = {'crossref': 50, 'openalex': 100, 'arxiv': 100}
RETRY_DELAYS = (1, 2, 4, 8, 16, 30, 30, 60, 60)
RETRY_HTTP_STATUSES = {408, 429, 500, 502, 503, 504}
ATOM = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def plain(value):
    if not value:
        return None
    parser = Text()
    parser.feed(str(value))
    return ' '.join(html.unescape(' '.join(parser.parts)).split()) or None


def doi(value):
    text = url.unquote(str(value or '')).strip()
    text = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', text, flags=re.I)
    return text.lower() if re.fullmatch(r'10\.\d{4,9}/\S+', text, flags=re.I) else None


def publisher_group(record):
    identifier = record.get('doi') or ''
    for group, prefix in PREFIXES.items():
        if identifier.startswith(prefix + '/'):
            return group
    text = ' '.join(str(record.get(k) or '') for k in ('publisher', 'venue', 'source_url')).lower()
    if re.search(r'\bieee\b|institute of electrical and electronics engineers', text):
        return 'ieee'
    if re.search(r'\bacm\b|association for computing machinery', text):
        return 'acm'
    return None


def candidate_url(value):
    parsed = url.urlsplit(value or '')
    host = (parsed.hostname or '').lower()
    # OA metadata alone is not authorization for automated publisher-site downloads.
    if parsed.scheme not in ('http', 'https') or not host or parsed.username or parsed.password:
        return False
    blocked = ('ieee.org', 'computer.org', 'acm.org', 'doi.org')
    return not any(host == domain or host.endswith('.' + domain) for domain in blocked)


def base_record(provider, title, identifier=None, source=None):
    identifier = doi(identifier)
    return dict(title=plain(title), authors=[], year=None, venue=None, publisher=None,
                doi=identifier, arxiv_id=None,
                canonical_url='https://doi.org/' + identifier if identifier else source,
                source_url=source, abstract=None, publication_stage='unknown',
                peer_review_status='unverified', publication_evidence=[],
                public_pdf_candidates=[], metadata_sources=[], abstract_sources=[],
                retrieval_status='metadata_only', local_path=None, sha256=None)


def crossref(item):
    first = lambda values: values[0] if isinstance(values, list) and values else None
    r = base_record('crossref', first(item.get('title')), item.get('DOI'), item.get('URL'))
    r['authors'] = [' '.join(x for x in (a.get('given'), a.get('family')) if x) or a.get('name')
                    for a in (item.get('author') or [])]
    r['authors'] = [a for a in r['authors'] if a]
    for field in ('published', 'published-print', 'published-online', 'issued'):
        parts = item.get(field, {}).get('date-parts', [])
        if parts and parts[0]:
            r['year'] = parts[0][0]
            break
    r.update(venue=plain(first(item.get('container-title'))), publisher=item.get('publisher'),
             abstract=plain(item.get('abstract')))
    kind = item.get('type')
    if kind in ('journal-article', 'proceedings-article') and r['venue']:
        r['publication_stage'] = 'published_candidate'
    elif kind == 'posted-content':
        r['publication_stage'] = 'preprint'
    r['publication_evidence'] = [{'provider': 'crossref', 'type': kind, 'venue': r['venue']}]
    # Crossref's link list may describe subscription/TDM endpoints; do not infer OA access.
    return r


def openalex(item):
    location = item.get('primary_location') or {}
    source = location.get('source') or {}
    r = base_record('openalex', item.get('title') or item.get('display_name'), item.get('doi'),
                    location.get('landing_page_url') or item.get('id'))
    r.update(authors=[a.get('author', {}).get('display_name') for a in (item.get('authorships') or [])
                      if a.get('author', {}).get('display_name')],
             year=item.get('publication_year'), venue=source.get('display_name'))
    inverse = item.get('abstract_inverted_index') or {}
    tokens = sorted((pos, word) for word, positions in inverse.items() for pos in positions)
    r['abstract'] = ' '.join(word for _, word in tokens) or None
    if location.get('is_published') is True and source.get('type') in ('journal', 'conference'):
        r['publication_stage'] = 'published_candidate'
    elif item.get('type') == 'preprint' or source.get('type') == 'repository':
        r['publication_stage'] = 'preprint'
    r['publication_evidence'] = [{'provider': 'openalex', 'type': item.get('type'),
             'source_type': source.get('type'), 'is_published': location.get('is_published'),
        'venue': r['venue']}]
    for loc in (item.get('locations') or []):
        if loc.get('is_oa') is True and candidate_url(loc.get('pdf_url')):
            r['public_pdf_candidates'].append({'url': loc['pdf_url'], 'provider': 'openalex',
                'access_evidence': 'location.is_oa=true', 'requires_verification': True})
    return r


def semantic(item):
    ids = item.get('externalIds') or {}
    r = base_record('semantic-scholar', item.get('title'), ids.get('DOI'), item.get('url'))
    r.update(authors=[a['name'] for a in (item.get('authors') or []) if a.get('name')],
             year=item.get('year'), venue=item.get('venue') or None,
             abstract=item.get('abstract') or None, arxiv_id=ids.get('ArXiv'))
    kinds = item.get('publicationTypes') or []
    if r['venue'] and set(kinds) & {'JournalArticle', 'Conference'}:
        r['publication_stage'] = 'published_candidate'
    r['publication_evidence'] = [{'provider': 'semantic-scholar', 'types': kinds, 'venue': r['venue']}]
    pdf = item.get('openAccessPdf') or {}
    if pdf.get('status') in ('GOLD', 'GREEN', 'HYBRID', 'BRONZE') and candidate_url(pdf.get('url')):
        r['public_pdf_candidates'].append({'url': pdf['url'], 'provider': 'semantic-scholar',
            'access_evidence': 'openAccessPdf.status=' + pdf['status'], 'requires_verification': True})
    return r


def arxiv(entry):
    get = lambda name: entry.findtext(name, '', ATOM).strip()
    source = get('a:id')
    if '/api/errors' in source or get('a:title') == 'Error':
        raise ValueError('arXiv API error: ' + get('a:summary'))
    version = source.split('/abs/')[-1]
    r = base_record('arxiv', get('a:title'), get('x:doi'), source)
    r.update(authors=[a.findtext('a:name', '', ATOM) for a in entry.findall('a:author', ATOM)],
             year=int(get('a:published')[:4]) if get('a:published') else None,
             venue=get('x:journal_ref') or None, abstract=plain(get('a:summary')),
             arxiv_id=re.sub(r'v\d+$', '', version), arxiv_version=version,
             publication_stage='preprint')
    r['publication_evidence'] = [{'provider': 'arxiv', 'journal_ref': r['venue'],
                                 'note': 'Author-supplied publication hints need verification'}]
    for link in entry.findall('a:link', ATOM):
        if link.get('title') == 'pdf' and candidate_url(link.get('href')):
            r['public_pdf_candidates'].append({'url': link.get('href'), 'provider': 'arxiv',
                'access_evidence': 'arXiv Atom PDF link', 'requires_verification': True})
    return r


def merge_records(records):
    merged = {}
    priority = {'published_candidate': 0, 'unknown': 1, 'preprint': 2}
    for r in records:
        key = ('doi:' + r['doi']) if r['doi'] else (
            'arxiv:' + r['arxiv_id'] if r['arxiv_id'] else r['metadata_sources'][0]['record_url'])
        r['id'] = key
        if key not in merged:
            merged[key] = r
            continue
        old = merged[key]
        for field in ('title', 'authors', 'year', 'venue', 'publisher', 'doi', 'arxiv_id', 'abstract'):
            if not old.get(field) and r.get(field):
                old[field] = r[field]
        for field in ('metadata_sources', 'abstract_sources', 'publication_evidence', 'public_pdf_candidates'):
            for value in r[field]:
                if value not in old[field]:
                    old[field].append(value)
        if priority[r['publication_stage']] < priority[old['publication_stage']]:
            old['publication_stage'] = r['publication_stage']
        if r['title'] and old['title'] and plain(r['title']).casefold() != plain(old['title']).casefold():
            old.setdefault('title_variants', []).append(r['title'])
    for r in merged.values():
        r['publisher_group'] = publisher_group(r)
        r['download_policy'] = 'verify_api_provided_public_source' if r['public_pdf_candidates'] else 'metadata_only'
        r['abstract_missing'] = not bool(r['abstract'])
    return sorted(merged.values(), key=lambda r: (priority[r['publication_stage']], r['title'] or ''))


def select_records(records, limit, publisher):
    records = merge_records(records)
    if publisher != 'both':
        return records[:limit]
    # Do not let the first publisher consume the entire per-provider result cap.
    groups = [[r for r in records if r['publisher_group'] == name] for name in ('ieee', 'acm')]
    selected = []
    while any(groups) and len(selected) < limit:
        for group in groups:
            if group and len(selected) < limit:
                selected.append(group.pop(0))
    return selected


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class APIRequestError(ValueError):
    def __init__(self, message, retryable=False, retry_after=None, status=None):
        super().__init__(message)
        self.retryable, self.retry_after, self.status = retryable, retry_after, status


def retry_after_seconds(value):
    if not value:
        return 0
    try:
        if str(value).strip().isdigit():
            return float(value)
        date = parsedate_to_datetime(value)
        return max(0, (date - dt.datetime.now(dt.timezone.utc)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return 0


class Client:
    def __init__(self, directory, budget, max_retries=9):
        self.directory, self.budget = directory, budget
        self.events, self.last = [], {}
        self.max_retries = max_retries
        self.failures, self.deferred = {}, {}
        self.opener = urllib.request.build_opener(NoRedirect())

    def get(self, provider, endpoint, params):
        return self.request(provider, endpoint, params)

    def post(self, endpoint, params, payload):
        if endpoint not in ('https://api.semanticscholar.org/graph/v1/paper/batch',
                            'https://api.semanticscholar.org/graph/v1/author/batch'):
            raise ValueError('POST is limited to documented Semantic Scholar batch lookups')
        return self.request('semantic-scholar', endpoint, params, payload)

    def request(self, provider, endpoint, params, payload=None):
        if provider in self.deferred:
            raise ValueError('Provider deferred: ' + self.deferred[provider])
        attempt = 0
        while True:
            before = len(self.events)
            delay = None
            attempt += 1
            try:
                result = self._request_once(provider, endpoint, params, payload)
                self.failures[provider] = 0
                self.events[-1].update(attempt_number=attempt, consecutive_failures=0,
                                      retry_status='success')
                return result
            except APIRequestError as exc:
                failures = self.failures.get(provider, 0) + 1
                self.failures[provider] = failures
                event = self.events[-1]
                event.update(attempt_number=attempt, consecutive_failures=failures,
                             retryable=exc.retryable)
                if not exc.retryable:
                    event['retry_status'] = 'not_retryable'
                    if exc.status in (401, 403):
                        self.deferred[provider] = str(exc)
                    raise
                if failures > self.max_retries:
                    event['retry_status'] = 'retries_exhausted'
                    self.deferred[provider] = 'Retry limit exhausted; ' + str(exc)
                    raise
                if len(self.events) >= self.budget:
                    event['retry_status'] = 'budget_exhausted'
                    raise
                policy_delay = RETRY_DELAYS[failures - 1]
                pacing = (3.1 if provider == 'arxiv' else 1.1) - (time.monotonic() - self.last.get(provider, 0))
                delay = max(policy_delay, retry_after_seconds(exc.retry_after), pacing)
                event.update(retry_status='scheduled', policy_delay_seconds=policy_delay,
                             retry_delay_seconds=delay)
                print(f'{provider}: attempt {attempt} failed; retry after {delay:g}s '
                      f'(consecutive failures {failures}/{self.max_retries})', file=sys.stderr, flush=True)
            finally:
                if len(self.events) > before:
                    with (self.directory / 'requests.jsonl').open('a') as stream:
                        stream.write(json.dumps(self.events[-1]) + '\n')
            # Persist the failed attempt before waiting; Ctrl-C leaves usable evidence.
            # Split unusually long Retry-After values into waits of at most 60 seconds.
            remaining = delay
            while remaining > 0:
                interval = min(remaining, 60)
                time.sleep(interval)
                remaining -= interval

    def _request_once(self, provider, endpoint, params, payload=None):
        if len(self.events) >= self.budget:
            raise ValueError('Request budget exhausted; provider/path left unvisited')
        if url.urlsplit(endpoint).hostname not in HOSTS:
            raise ValueError('Only documented metadata API hosts are permitted')
        wait = (3.1 if provider == 'arxiv' else 1.1) - (time.monotonic() - self.last.get(provider, 0))
        if wait > 0:
            time.sleep(wait)
        full_url = endpoint + ('?' + url.urlencode(params) if params else '')
        method = 'GET' if payload is None else 'POST'
        event = {'provider': provider, 'request_url': full_url, 'started_at': utc(), 'method': method}
        if payload is not None:
            event['request_body'] = payload
        self.events.append(event)
        headers = {'User-Agent': 'HermesResearchCollector/1.0', 'Accept': 'application/json, application/atom+xml'}
        if payload is not None:
            headers['Content-Type'] = 'application/json'
        if provider == 'semantic-scholar':
            key = os.environ.get('SEMANTIC_SCHOLAR_API_KEY') or os.environ.get('S2_API_KEY')
            if key:
                headers['x-api-key'] = key
        if provider == 'openalex' and os.environ.get('OPENALEX_API_KEY'):
            headers['Authorization'] = 'Bearer ' + os.environ['OPENALEX_API_KEY']
        self.last[provider] = time.monotonic()
        try:
            req = urllib.request.Request(full_url, headers=headers, method=method,
                                         data=json.dumps(payload).encode() if payload is not None else None)
            with self.opener.open(req, timeout=30) as response:
                body = response.read(16 * 1024 * 1024 + 1)
                if len(body) > 16 * 1024 * 1024:
                    raise ValueError('API response exceeded 16 MiB; narrow the query')
                event['http_status'] = response.status
            path = self.directory / f'{len(self.events):02d}-{provider}.raw'
            path.write_bytes(body)
            event['raw_path'] = str(path)
            return body, event
        except urllib.error.HTTPError as exc:
            event.update(http_status=exc.code, retry_after=exc.headers.get('Retry-After'),
                         error='HTTP ' + str(exc.code))
            path = self.directory / f'{len(self.events):02d}-{provider}.error.txt'
            path.write_bytes(exc.read(4096))
            event['raw_path'] = str(path)
            raise APIRequestError(f'{provider}: HTTP {exc.code}; preserve error, use another provider',
                                  retryable=exc.code in RETRY_HTTP_STATUSES,
                                  retry_after=event['retry_after'], status=exc.code) from exc
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            event['error'] = str(exc)
            raise APIRequestError(f'{provider}: transport error: {exc}', retryable=True) from exc
        except (OSError, ValueError) as exc:
            event['error'] = str(exc)
            raise
        finally:
            event['finished_at'] = utc()


def load_batch_ids(path, kind, provider='semantic-scholar'):
    text = path.read_text().strip()
    if text.startswith(('[', '{')):
        values = json.loads(text)
        if isinstance(values, dict):
            values = values.get('ids')
    else:
        values = [line.strip() for line in text.splitlines() if line.strip()]
    if not isinstance(values, list) or not values or any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError('Batch input must be a nonempty JSON string array, {"ids": [...]}, or one ID per line')
    ids, seen = [], set()
    for raw in values:
        value = raw.strip()
        if provider != 'semantic-scholar':
            value = provider_batch_id(value, kind, provider)
        elif kind == 'paper' and doi(value):
            value = 'DOI:' + doi(value)
        if provider == 'semantic-scholar' and kind == 'author' and not value.isdigit():
            raise ValueError('Author batch requires known numeric Semantic Scholar author IDs, not names')
        if value not in seen:
            ids.append(value)
            seen.add(value)
    return ids, len(values)


def parse_batch(body, ids):
    values = json.loads(body)
    if not isinstance(values, list) or len(values) != len(ids):
        raise ValueError('Batch response length/type mismatch; cannot safely align input IDs')
    if any(v is not None and not isinstance(v, dict) for v in values):
        raise ValueError('Unexpected batch result type; preserve raw response for review')
    return list(zip(ids, values))


def provider_batch_id(value, kind, provider):
    if provider == 'crossref':
        identifier = doi(value)
        if kind != 'paper' or not identifier or ',' in identifier:
            raise ValueError('Crossref batch needs DOIs without commas; use --doi for comma-containing DOIs')
        return 'DOI:' + identifier
    if provider == 'openalex':
        identifier = re.sub(r'^https?://(?:api\.)?openalex.org/(?:works/|authors/)?', '', value, flags=re.I)
        prefix = 'W' if kind == 'paper' else 'A'
        if re.fullmatch(prefix + r'\d+', identifier, re.I):
            return identifier.upper()
        if kind == 'paper' and doi(value) and not any(c in doi(value) for c in '|"'):
            return 'DOI:' + doi(value)
        identifier = re.sub(r'^(?:https?://orcid.org/|ORCID:)', '', value, flags=re.I)
        if kind == 'author' and re.fullmatch(r'\d{4}-\d{4}-\d{4}-\d{3}[\dX]', identifier, re.I):
            return 'ORCID:' + identifier.upper()
        raise ValueError('OpenAlex batch needs DOI/W IDs for papers, A IDs/ORCIDs for authors')
    identifier = re.sub(r'^(?:https?://(?:export\.)?arxiv.org/(?:abs|pdf)/|ARXIV:)', '', value, flags=re.I)
    identifier = re.sub(r'\.pdf$', '', identifier)
    if kind != 'paper' or not re.fullmatch(r'(?:\d{4}\.\d{4,5}|[a-z][a-z.\-]+/\d{7})(?:v[1-9]\d*)?', identifier, re.I):
        raise ValueError('arXiv batch requires known arXiv paper IDs, not DOIs or author names')
    return identifier.lower()


def batch_get_request(provider, kind, ids):
    if provider == 'crossref':
        params = {'filter': ','.join('doi:' + i[4:] for i in ids), 'rows': len(ids)}
        if os.environ.get('CROSSREF_MAILTO'):
            params['mailto'] = os.environ['CROSSREF_MAILTO']
        return 'https://api.crossref.org/works', params
    if provider == 'arxiv':
        return 'https://export.arxiv.org/api/query', {'id_list': ','.join(ids), 'max_results': len(ids)}
    field = ('doi' if ids[0].startswith('DOI:') else 'ids.openalex') if kind == 'paper' else (
        'orcid' if ids[0].startswith('ORCID:') else 'ids.openalex')
    values = [i.split(':', 1)[1] if ':' in i else i for i in ids]
    values = ['"' + v + '"' if ',' in v else v for v in values]
    params = {'filter': field + ':' + '|'.join(values), 'per_page': 100}
    if kind == 'author':
        params['select'] = 'id,display_name,orcid,last_known_institutions'
    return 'https://api.openalex.org/' + ('works' if kind == 'paper' else 'authors'), params


def batch_chunks(ids, provider, kind, size):
    groups = [ids]
    if provider == 'openalex':  # OR is valid within one filter, not between different attributes.
        groups = [[i for i in ids if (':' in i) == external] for external in (True, False)]
    for group in groups:
        chunk = []
        for identifier in group:
            trial = chunk + [identifier]
            if provider != 'semantic-scholar':
                endpoint, params = batch_get_request(provider, kind, trial)
                too_long = len(endpoint + '?' + url.urlencode(params)) > 7000
            else:
                too_long = False
            if chunk and (len(trial) > size or too_long):
                yield chunk
                chunk = []
            chunk.append(identifier)
            if provider != 'semantic-scholar':
                endpoint, params = batch_get_request(provider, kind, chunk)
                if len(endpoint + '?' + url.urlencode(params)) > 7000:
                    raise ValueError('One ID exceeds the safe GET URL length; use single-ID lookup')
        if chunk:
            yield chunk


def align_get_batch(provider, kind, body, ids):
    if provider == 'arxiv':
        feed = ET.fromstring(body)
        if feed.tag != '{' + ATOM['a'] + '}feed':
            raise ValueError('Expected arXiv Atom feed')
        entries = feed.findall('a:entry', ATOM)
        records = [arxiv(entry) for entry in entries]  # Also raises on the API error entry.
        matches = lambda r, i: r['arxiv_version'] == i if re.search(r'v\d+$', i) else r['arxiv_id'] == i
        complete = True  # No search_query; max_results explicitly covers every submitted ID.
    else:
        payload = json.loads(body)
        if provider == 'crossref':
            records = payload['message']['items']
            complete = payload['message']['total-results'] <= len(records)
            matches = lambda r, i: doi(r.get('DOI')) == i[4:]
        else:
            records = payload['results']
            complete = payload['meta']['count'] <= len(records)
            def matches(r, i):
                if i.startswith('DOI:'):
                    return doi(r.get('doi')) == i[4:]
                if i.startswith('ORCID:'):
                    return str(r.get('orcid') or '').rsplit('/', 1)[-1].upper() == i[6:]
                return str(r.get('id') or '').rsplit('/', 1)[-1].upper() == i
    if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
        raise ValueError('Unexpected batch response shape')
    if any(not any(matches(record, identifier) for identifier in ids) for record in records):
        raise ValueError('Returned identifier cannot be matched exactly; resolve aliases separately')
    aligned = []
    for identifier in ids:
        found = [r for r in records if matches(r, identifier)]
        if len(found) > 1:
            raise ValueError('Ambiguous duplicate returned ID; preserve raw response for review')
        if not found and not complete:
            raise ValueError('Incomplete batch response; absent IDs cannot be marked not_found')
        aligned.append((identifier, found[0] if found else None))
    return aligned


def run_batch(args):
    provider = getattr(args, 'providers', ['semantic-scholar'])[0]
    ids, input_count = load_batch_ids(args.batch_ids, args.batch_kind, provider)
    size = args.batch_size or (BATCH_LIMITS[args.batch_kind] if provider == 'semantic-scholar' else GET_BATCH_LIMITS[provider])
    chunks = list(batch_chunks(ids, provider, args.batch_kind, size))
    args.output_dir.mkdir(parents=True, exist_ok=False)
    client = Client(args.output_dir, args.request_budget, getattr(args, 'max_retries', 9))
    endpoint = 'https://api.semanticscholar.org/graph/v1/' + args.batch_kind + '/batch'
    fields = S2_FIELDS if args.batch_kind == 'paper' else S2_AUTHOR_FIELDS
    records, outcomes, errors = [], [], []
    parsed = 0
    stop_reason = None
    for chunk in chunks:
        if stop_reason or len(client.events) >= args.request_budget:
            outcomes.extend({'input_id': identifier, 'outcome': 'queued',
                             'reason': stop_reason or 'Request budget exhausted'}
                            for identifier in chunk)
            continue
        try:
            if provider == 'semantic-scholar':
                body, event = client.post(endpoint, {'fields': fields}, {'ids': chunk})
                aligned = parse_batch(body, chunk)
            else:
                endpoint, params = batch_get_request(provider, args.batch_kind, chunk)
                body, event = client.get(provider, endpoint, params)
                aligned = align_get_batch(provider, args.batch_kind, body, chunk)
            new_records, new_outcomes = [], []
            for identifier, item in aligned:
                provenance = {'provider': provider, 'request_url': event['request_url'],
                    'retrieved_at': event['finished_at'], 'raw_path': event['raw_path'], 'input_id': identifier}
                if item is None:
                    new_outcomes.append({'input_id': identifier, 'outcome': 'not_found',
                                     'raw_path': event['raw_path']})
                    continue
                key = 'paperId' if args.batch_kind == 'paper' else 'authorId'
                if provider == 'semantic-scholar' and not item.get(key):
                    new_outcomes.append({'input_id': identifier, 'outcome': 'unresolved',
                                     'reason': 'Response object lacks ' + key, 'raw_path': event['raw_path']})
                    continue
                if args.batch_kind == 'paper':
                    record = {'semantic-scholar': semantic, 'crossref': crossref, 'openalex': openalex,
                              'arxiv': lambda r: r}[provider](item)
                    provenance['record_url'] = record['canonical_url'] or record['source_url'] or (
                        event['raw_path'] + '#input_id=' + identifier)
                    record['metadata_sources'] = [provenance]
                    record['abstract_sources'] = [provenance] if record['abstract'] else []
                    if provider == 'semantic-scholar':
                        record['semantic_scholar_id'] = item['paperId']
                    elif provider == 'openalex':
                        record['openalex_id'] = item['id']
                    new_records.append(record)
                    matched_id = merge_records([record])[0]['id']
                elif provider == 'semantic-scholar':
                    record = {'id': 's2author:' + str(item['authorId']), 'author_id': str(item['authorId']),
                        'name': item.get('name'), 'url': item.get('url'),
                        'affiliations': item.get('affiliations') or [], 'metadata_sources': [provenance]}
                    new_records.append(record)
                    matched_id = record['id']
                else:
                    author_id = item['id'].rsplit('/', 1)[-1]
                    record = {'id': 'openalex-author:' + author_id, 'author_id': author_id,
                        'name': item.get('display_name'), 'url': item['id'], 'orcid': item.get('orcid'),
                        'affiliations': item.get('last_known_institutions') or [], 'metadata_sources': [provenance]}
                    new_records.append(record)
                    matched_id = record['id']
                new_outcomes.append({'input_id': identifier, 'outcome': 'matched',
                                 'record_id': matched_id, 'raw_path': event['raw_path']})
            records.extend(new_records)
            outcomes.extend(new_outcomes)
            parsed += 1
        except (OSError, ValueError, KeyError, ET.ParseError) as exc:
            errors.append({'ids': chunk, 'error': str(exc)})
            outcomes.extend({'input_id': identifier, 'outcome': 'unavailable', 'reason': str(exc)}
                            for identifier in chunk)
            if provider in client.deferred or (client.events and client.events[-1].get('http_status') in (401, 403, 429)):
                stop_reason = client.deferred.get(provider) or 'Provider access/rate limit; defer remaining IDs'
    if args.batch_kind == 'paper':
        records = merge_records(records)
    else:
        records = list({record['id']: record for record in records}.values())
    record_path = args.output_dir / ('api-records.jsonl' if args.batch_kind == 'paper' else 'api-authors.jsonl')
    record_path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records))
    (args.output_dir / 'batch-results.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in outcomes))
    counts = {status: sum(r['outcome'] == status for r in outcomes)
              for status in ('matched', 'not_found', 'unresolved', 'unavailable', 'queued')}
    manifest = {'mode': provider + '-batch', 'provider': provider, 'record_type': args.batch_kind,
        'input_id_count': input_count, 'unique_input_ids': len(ids),
        'duplicate_input_ids_removed': input_count - len(ids), 'batch_size': size,
        'http_requests': len(client.events), 'max_retries': client.max_retries,
        'retry_delays_seconds': list(RETRY_DELAYS), 'successful_requests': sum(e.get('http_status') == 200 for e in client.events),
        'parsed_requests': parsed, 'normalized_unique_records': len(records),
        'lookup_outcomes': counts, 'record_path': str(record_path), 'errors': errors,
        'pdfs_downloaded': 0, 'finished_at': utc(),
        'note': 'Known-ID metadata lookups only. Outcomes are not topical-relevance labels; author records are not papers.'}
    (args.output_dir / 'api-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    return 0 if parsed else 1


def requests_for(provider, args):
    if args.doi:
        encoded = url.quote(args.doi, safe='')
        if provider == 'crossref':
            return [('https://api.crossref.org/works/' + encoded, {})]
        if provider == 'openalex':
            return [('https://api.openalex.org/works', {'filter': 'doi:https://doi.org/' + args.doi, 'per_page': 1})]
        if provider == 'semantic-scholar':
            return [('https://api.semanticscholar.org/graph/v1/paper/DOI:' + encoded, {'fields': S2_FIELDS})]
        return []  # arXiv has no documented DOI-search field; use a verified arXiv ID/title separately.
    if provider == 'crossref':
        groups = {'any': [None], 'both': ['ieee', 'acm']}.get(args.publisher, [args.publisher])
        calls = []
        for group in groups:
            for kind in ('journal-article', 'proceedings-article'):
                filters = ['type:' + kind]
                if group:
                    filters.append('prefix:' + PREFIXES[group])
                calls.append(('https://api.crossref.org/works', {'query.bibliographic': args.query,
                    'rows': max(1, math.ceil(args.max_per_api / (len(groups) * 2))), 'filter': ','.join(filters)}))
        return calls
    if provider == 'openalex':
        return [('https://api.openalex.org/works', {'search': args.query,
                 'filter': 'primary_location.is_published:true', 'per_page': min(50, args.max_per_api * 5)})]
    if provider == 'semantic-scholar':
        return [('https://api.semanticscholar.org/graph/v1/paper/search/bulk',
                 {'query': args.query, 'fields': S2_FIELDS, 'publicationTypes': 'JournalArticle,Conference'})]
    query = args.query
    if not re.search(r'(?:^|\s)(?:ti|au|abs|co|jr|cat|rn|id|all):', query):
        try:
            terms = shlex.split(query)
        except ValueError:
            terms = query.split()  # Natural-language apostrophes need not be shell quotes.
        query = ' AND '.join('all:"' + term.replace('"', '') + '"' for term in terms)
    return [('https://export.arxiv.org/api/query', {'search_query': query,
             'max_results': args.max_per_api, 'sortBy': 'relevance'})]


def parse_response(provider, body, lookup):
    if provider == 'arxiv':
        return [arxiv(e) for e in ET.fromstring(body).findall('a:entry', ATOM)]
    payload = json.loads(body)
    if provider == 'crossref':
        message = payload['message']
        return [crossref(i) for i in ([message] if lookup else message['items'])]
    if provider == 'openalex':
        return [openalex(i) for i in payload['results']]
    return [semantic(i) for i in ([payload] if lookup else payload.get('data', []))]


def run(args):
    args.output_dir.mkdir(parents=True, exist_ok=False)
    client = Client(args.output_dir, args.request_budget, getattr(args, 'max_retries', 9))
    records, excluded, errors = [], [], []
    seen_count, parsed_requests = 0, 0
    skipped_providers = []
    for provider in args.providers:
        retained = []
        calls = requests_for(provider, args)
        if not calls:
            skipped_providers.append({'provider': provider, 'reason': 'No documented DOI lookup; use a verified title or arXiv ID'})
        for endpoint, params in calls:
            if provider == 'crossref' and os.environ.get('CROSSREF_MAILTO'):
                params['mailto'] = os.environ['CROSSREF_MAILTO']
            try:
                body, event = client.get(provider, endpoint, params)
                items = parse_response(provider, body, bool(args.doi))
                parsed_requests += 1
                seen_count += len(items)
                for index, r in enumerate(items):
                    provenance = {'provider': provider, 'request_url': event['request_url'],
                        'retrieved_at': event['finished_at'], 'raw_path': event['raw_path'],
                        'record_url': r['canonical_url'] or r['source_url'] or
                                      (event['raw_path'] + '#record=' + str(index))}
                    r['metadata_sources'] = [provenance]
                    if r['abstract']:
                        r['abstract_sources'] = [provenance]
                    group = publisher_group(r)
                    matches = args.publisher == 'any' or group == args.publisher or (
                        args.publisher == 'both' and group in PREFIXES)
                    if matches:
                        retained.append(r)
                    else:
                        excluded.append(r)
            except (OSError, ValueError, KeyError, ET.ParseError) as exc:
                errors.append({'provider': provider, 'request_url': endpoint, 'error': str(exc)})
        # Crossref first and publication-stage ordering never score research value.
        records.extend(select_records(retained, args.max_per_api, args.publisher))
    records = merge_records(records)
    record_path = args.output_dir / 'api-records.jsonl'
    record_path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records))
    (args.output_dir / 'outside-publisher-scope.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in excluded))
    manifest = {'started_query': args.query, 'doi_lookup': args.doi, 'publisher_scope': args.publisher,
        'providers_requested': args.providers, 'http_requests': len(client.events),
        'max_retries': client.max_retries, 'retry_delays_seconds': list(RETRY_DELAYS),
        'successful_requests': sum(e.get('http_status') == 200 for e in client.events),
        'raw_metadata_leads': seen_count, 'normalized_unique_records': len(records),
        'outside_publisher_scope': len(excluded), 'errors': errors, 'finished_at': utc(),
        'record_path': str(record_path), 'pdfs_downloaded': 0, 'parsed_requests': parsed_requests,
        'providers_skipped': skipped_providers,
        'note': 'API leads are not relevance-screened. Raw responses retain records beyond the output cap.'}
    (args.output_dir / 'api-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))
    return 0 if parsed_requests else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('query', nargs='?')
    parser.add_argument('--doi')
    parser.add_argument('--publisher', choices=('any', 'ieee', 'acm', 'both'), default='any')
    parser.add_argument('--providers')
    parser.add_argument('--batch-ids', type=Path, help='JSON array/{ids: [...]} or newline-separated known IDs')
    parser.add_argument('--batch-kind', choices=('paper', 'author'), default='paper')
    parser.add_argument('--batch-size', type=int, help='Optional smaller chunk size; provider/type limits apply')
    parser.add_argument('--max-per-api', type=int, default=5)
    parser.add_argument('--request-budget', type=int, default=12)
    parser.add_argument('--max-retries', type=int, default=9,
                        help='Retryable failures before deferral: 0..9 retries; default 9')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    if args.doi:
        args.doi = doi(args.doi)
        if not args.doi:
            parser.error('--doi must be a DOI or a DOI resolver URL')
    if sum(bool(v) for v in (args.query, args.doi, args.batch_ids)) != 1:
        parser.error('Provide exactly one keyword query, --doi, or --batch-ids')
    args.providers = (args.providers or ('semantic-scholar' if args.batch_ids else ','.join(PROVIDERS))).split(',')
    if len(set(args.providers)) != len(args.providers) or any(p not in PROVIDERS for p in args.providers):
        parser.error('Unknown or repeated provider; use ' + ','.join(PROVIDERS))
    if not 1 <= args.max_per_api <= 20 or not 1 <= args.request_budget <= 20:
        parser.error('--max-per-api and --request-budget must each be between 1 and 20')
    if not 0 <= args.max_retries <= len(RETRY_DELAYS):
        parser.error('--max-retries must be between 0 and 9')
    if args.batch_ids:
        if len(args.providers) != 1 or args.publisher != 'any':
            parser.error('Batch lookup requires exactly one provider and --publisher any')
        provider = args.providers[0]
        if args.batch_kind == 'author' and provider not in ('semantic-scholar', 'openalex'):
            parser.error('Author batch is supported only by Semantic Scholar and OpenAlex')
        limit = BATCH_LIMITS[args.batch_kind] if provider == 'semantic-scholar' else GET_BATCH_LIMITS[provider]
        if args.batch_size is not None and not 1 <= args.batch_size <= limit:
            parser.error('Batch size exceeds the provider/type limit: ' + str(limit))
        args.batch_ids = args.batch_ids.expanduser().resolve()
    elif args.batch_size is not None or args.batch_kind != 'paper':
        parser.error('--batch-kind/--batch-size require --batch-ids')
    args.output_dir = args.output_dir.expanduser().resolve()
    try:
        return run_batch(args) if args.batch_ids else run(args)
    except (OSError, ValueError) as exc:
        parser.exit(1, str(exc) + '\n')


if __name__ == '__main__':
    sys.exit(main())
