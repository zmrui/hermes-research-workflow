"""Explicit, isolated revisions. Imported by summary_state; ordinary CLI is unchanged.

Immutable candidates + atomic manifest pointer are the publication boundary.
A durable COMMITTING journal permits recovery after any publication step.
"""
import fcntl
import hashlib
import json
from pathlib import Path
import re
import subprocess


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()


def fingerprint(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def job_path(h, args):
    run = args.revision_run
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,119}', run):
        raise ValueError('Invalid revision run identifier')
    source = str(Path(args.pdf).expanduser().resolve())
    key = hashlib.sha256(source.encode()).hexdigest()
    return args.workspace / 'state/revisions' / run / (key + '.json')


def load(h, args):
    path = job_path(h, args)
    if not path.is_file():
        raise ValueError('Revision must be prepared first')
    return json.loads(path.read_text())


def save(h, args, job):
    job['updated_at'] = h.now()
    h.atomic_write(job_path(h, args), encoded(job))


def indexes(collection):
    # Never infer or edit the collector's index.jsonl. This installation has no
    # summary index. Fail closed if an unrecognized one is later introduced.
    root = Path(collection) / 'summaries'
    names = {'index.md', 'index.json', 'index.jsonl', 'summary-index.json',
             'summary-index.md', 'summary-index.jsonl', 'readme.md'}
    return sorted(str(p) for p in root.rglob('*') if p.is_file() and p.name.lower() in names)


def verify_published(h, job, current):
    record = job.get('published_record')
    return bool(record and current == record and
                h.digest(job['source_pdf']) == job['source_sha256'] and
                Path(record['summary_path']).is_file() and
                h.digest(record['summary_path']) == record['summary_sha256'])


def prepare(h, args):
    path = job_path(h, args)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = h.job_for(args.pdf)
        old = h.read_state(args.workspace).get(current['source_pdf'])
        if path.exists():
            job = load(h, args)
            if job['source_sha256'] != current['source_sha256']:
                raise ValueError('Source changed in this revision run; start a new run after reviewing the new bytes')
            if job['status'] in ('COMMITTING', 'COMMITTED') and verify_published(h, job, old):
                job['status'] = 'COMMITTED'
                save(h, args, job)
                return {**job, 'result': 'SKIPPED_ALREADY_COMMITTED'}
            if job['status'] == 'COMMITTED':
                raise ValueError('Previously committed revision no longer matches active source/summary')
            if fingerprint(old) != job['base_record_fingerprint']:
                raise ValueError('Active record changed; reconcile before resuming revision')
            if job.get('extracted_text_path') and Path(job['extracted_text_path']).is_file():
                if job['status'] == 'FAILED':
                    job['status'] = 'PENDING'
                    job.pop('error', None)
                    save(h, args, job)
                return {**job, 'result': 'RESUMED'}
        else:
            if not old or old.get('status') not in ('SUMMARIZED', 'PARTIAL'):
                raise ValueError('Explicit revision requires an existing committed summary')
            summary = Path(old['summary_path'])
            if not summary.is_file() or h.digest(summary) != old.get('summary_sha256'):
                raise ValueError('Existing summary hash mismatch')
            if old.get('source_sha256') != current['source_sha256']:
                raise ValueError('Existing source hash mismatch; reconcile changed source first')
            found = indexes(current['collection'])
            if found:
                raise ValueError('Existing summary index needs an explicit format adapter: ' + ', '.join(found))
            target = Path(current['summary_path'])
            target = target.with_name(target.stem + '-revision-' + args.revision_run + '.md')
            draft = args.workspace / 'state/drafts' / target.name
            job = {**current, 'revision_run': args.revision_run, 'summary_path': str(target),
                   'canonical_summary_path': current['summary_path'], 'draft_path': str(draft),
                   'base_record': old, 'base_record_fingerprint': fingerprint(old),
                   'summary_indexes': found, 'status': 'PENDING', 'started_at': h.now()}
            save(h, args, job)
        try:
            pdf = Path(job['source_pdf'])
            with pdf.open('rb') as stream:
                if b'%PDF-' not in stream.read(1024):
                    raise ValueError('Not a PDF')
            info = subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True, check=True, timeout=60)
            match = re.search(r'^Pages:\s+(\d+)', info.stdout, re.M)
            if not match:
                raise ValueError('PDF page count unavailable')
            pages = int(match[1])
            cache = args.workspace / 'state/extracted' / job['source_sha256']
            text_path, validation_path = cache.with_suffix('.txt'), cache.with_suffix('.json')
            chunks = []
            warnings = []
            for page in range(1, pages + 1):
                out = subprocess.run(['pdftotext', '-layout', '-f', str(page), '-l', str(page), str(pdf), '-'], capture_output=True, text=True, check=True, timeout=120)
                body = out.stdout.removesuffix('\f')
                if '\f' in body:
                    warnings.append(f'Internal form feed normalized on physical page {page}')
                    body = body.replace('\f', '\n')
                chunks.append(body)
                if out.stderr:
                    warnings.append(out.stderr)
            if sum(len(c.strip()) for c in chunks) < 100:
                raise ValueError('No usable text; OCR/manual inspection required')
            if h.digest(pdf) != job['source_sha256']:
                raise ValueError('Source changed during extraction')
            marked = '\n'.join(f'=== PDF page {i} ===\n{c}' for i, c in enumerate(chunks, 1))
            h.atomic_write(text_path, marked.encode())
            validation = {'source_sha256': job['source_sha256'], 'pdfinfo': info.stdout,
                          'extraction_stderr': '\n'.join(warnings),
                          'pages_with_little_text': [i for i, c in enumerate(chunks, 1) if len(c.strip()) < 80]}
            h.atomic_write(validation_path, encoded(validation))
            job.update(pdf_pages=pages, extracted_text_path=str(text_path),
                       extraction_validation_path=str(validation_path),
                       pages_with_little_text=validation['pages_with_little_text'], status='PENDING')
            Path(job['draft_path']).parent.mkdir(parents=True, exist_ok=True)
            job.pop('error', None)
            save(h, args, job)
            return job
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            job.update(status='FAILED', error=str(exc))
            save(h, args, job)
            raise


def commit(h, args):
    path = job_path(h, args)
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job = load(h, args)
        # Serialize publication against ordinary writers as well as revisions.
        manifest = args.workspace / 'state/summary-manifest.jsonl'
        with manifest.with_suffix('.lock').open('a') as state_lock:
            fcntl.flock(state_lock, fcntl.LOCK_EX)
            records = h.read_state(args.workspace)
            old = records.get(job['source_pdf'])
            if h.digest(job['source_pdf']) != job['source_sha256']:
                raise ValueError('Source changed since revision preparation')
            if job['status'] in ('COMMITTING', 'COMMITTED') and verify_published(h, job, old):
                job['status'] = 'COMMITTED'
                save(h, args, job)
                return {**job, 'result': 'SKIPPED_ALREADY_COMMITTED'}
            if fingerprint(old) != job['base_record_fingerprint']:
                raise ValueError('Active record changed since revision preparation')
            if not Path(old['summary_path']).is_file() or h.digest(old['summary_path']) != old['summary_sha256']:
                raise ValueError('Old summary changed since revision preparation')
            if indexes(job['collection']) != job['summary_indexes']:
                raise ValueError('Summary index changed; reconcile before publication')
            draft = Path(args.draft).resolve()
            if draft != Path(job['draft_path']).resolve() or not draft.is_relative_to((args.workspace / 'state/drafts').resolve()):
                raise ValueError('Draft does not match revision assignment')
            text = draft.read_text()
            h.validate_summary(text, job, args.status)
            review_path = Path(args.review).resolve()
            if not review_path.is_relative_to((args.workspace / 'state').resolve()):
                raise ValueError('Review must be in summarizer-owned state')
            review = json.loads(review_path.read_text())
            if (review.get('source_pdf') != job['source_pdf'] or
                    review.get('source_sha256') != job['source_sha256'] or
                    review.get('draft_sha256') != h.digest(draft) or
                    review.get('status') != args.status):
                raise ValueError('Review identity, status or draft hash mismatch')
            for gate in ('correctness', 'completeness', 'final_quality'):
                check = review.get(gate, {})
                if check.get('passed') is not True or not check.get('notes'):
                    raise ValueError('Missing successful review gate: ' + gate)
            if old['status'] == 'PARTIAL' and args.status != 'PARTIAL':
                resolution = review.get('coverage_resolution', {})
                if resolution.get('resolved') is not True or not resolution.get('evidence'):
                    raise ValueError('PARTIAL coverage requires explicit source-grounded resolution')
            target = Path(job['summary_path'])
            content_hash = h.digest(draft)
            if target.exists() and h.digest(target) != content_hash:
                raise ValueError('Immutable revision target already exists with different bytes')
            history = args.workspace / 'state/history' / (Path(old['summary_path']).stem + '-' + old['summary_sha256'][:12] + '.md')
            if history.exists() and h.digest(history) != old['summary_sha256']:
                raise ValueError('History collision')
            h.atomic_write(history, Path(old['summary_path']).read_bytes())
            previous = list(old.get('previous_versions', []))
            previous.append({k: old.get(k) for k in ('source_sha256', 'schema_version', 'summary_path', 'summary_sha256', 'status', 'updated_at')})
            record = {k: job[k] for k in ('paper_id', 'source_pdf', 'source_sha256', 'collection', 'metadata_hint', 'schema_version', 'summary_path', 'pdf_pages', 'extracted_text_path', 'extraction_validation_path', 'pages_with_little_text', 'draft_path', 'canonical_summary_path', 'revision_run')}
            record.update(status=args.status, summary_sha256=content_hash, previous_versions=previous,
                          revision_history_path=str(history), review_path=str(review_path),
                          review_sha256=h.digest(review_path), completed_at=h.now(), updated_at=h.now())
            job.update(status='COMMITTING', published_record=record, history_path=str(history))
            save(h, args, job)
            h.atomic_write(target, text.encode())
            if h.digest(job['source_pdf']) != job['source_sha256']:
                raise ValueError('Source changed immediately before publication')
            records[job['source_pdf']] = record
            data = ''.join(json.dumps(records[k], ensure_ascii=False) + '\n' for k in sorted(records))
            # Single atomic pointer switch; until this point the old record is valid.
            h.atomic_write(manifest, data.encode())
            job['status'] = 'COMMITTED'
            save(h, args, job)
            return job


def fail(h, args):
    path = job_path(h, args)
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        job = load(h, args)
        if job['status'] in ('COMMITTING', 'COMMITTED'):
            raise ValueError('Reconcile publication before marking revision failed')
        job.update(status='FAILED', error=args.error)
        save(h, args, job)
        return job
