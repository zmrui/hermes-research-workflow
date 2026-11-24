"""Isolated real-PDF regression tests; fixtures are not research summaries."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / 'profiles/summarizer/skills/research/paper-summary/scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('summary_state_tested', SCRIPTS / 'summary_state.py')
h = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = h
spec.loader.exec_module(h)
r = h.revision_state


def pdf_bytes():
    text = ('Explicit revision test fixture, not a research paper. ' * 4).encode()
    stream = b'BT /F1 10 Tf 30 700 Td (' + text + b') Tj ET'
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>', b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>', b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>', b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream']
    data, offsets = b'%PDF-1.4\n', [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f'{i} 0 obj\n'.encode() + obj + b'\nendobj\n'
    start = len(data)
    data += b'xref\n0 6\n0000000000 65535 f \n'
    data += b''.join(f'{n:010d} 00000 n \n'.encode() for n in offsets[1:])
    return data + f'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n'.encode()


def summary(job, status, label):
    lines = ['# Paper Summary']
    lines += [f'{k}: {label}' for k in ('Title', 'Authors', 'Year', 'Venue', 'DOI', 'arXiv')]
    lines += [f"Paper ID: {job['paper_id']}", f"Source PDF: {job['source_pdf']}", f"Source SHA256: {job['source_sha256']}", f"PDF pages: {job['pdf_pages']}", f'Summary status: {status}', f"Schema version: {job['schema_version']}"]
    for heading in h.HEADINGS:
        lines += ['', '## ' + heading, label]
        if job['schema_version'] == '3' and heading in h.ARGUMENT_HEADINGS:
            for sub in h.ARGUMENT_HEADINGS[heading]:
                lines += ['### ' + sub, label]
        if heading == 'Author-Stated Research Contributions':
            lines += ['### Introduction', label, '### Conclusion', label]
        if heading == 'Structural Novelty Analysis':
            for sub in h.STRUCTURAL_HEADINGS:
                lines += ['### ' + sub, label]
            lines += ['Classification: Unclear']
    return '\n'.join(lines) + '\n'


class RevisionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.root = Path(self.tmp.name).resolve()
        self.workspace = self.root / 'workspace'
        self.pdf = self.root / 'collection/papers/test.pdf'
        self.pdf.parent.mkdir(parents=True)
        self.pdf.write_bytes(pdf_bytes())
        self.args = SimpleNamespace(workspace=self.workspace, pdf=str(self.pdf), revision_run='regression')
        job = h.prepare(self.args)
        self.assertEqual(job['status'], 'PENDING')
        Path(job['draft_path']).write_text(summary(job, 'SUMMARIZED', 'old fixture'))
        self.old = h.commit(SimpleNamespace(**vars(self.args), draft=job['draft_path'], status='SUMMARIZED'))
        self.before = (self.workspace / 'state/summary-manifest.jsonl').read_bytes()
        self.old_bytes = Path(self.old['summary_path']).read_bytes()

    def tearDown(self):
        self.tmp.cleanup()

    def unchanged(self):
        self.assertEqual((self.workspace / 'state/summary-manifest.jsonl').read_bytes(), self.before)
        self.assertEqual(Path(self.old['summary_path']).read_bytes(), self.old_bytes)

    def candidate(self, status='SUMMARIZED'):
        job = r.prepare(h, self.args)
        self.unchanged()
        Path(job['draft_path']).write_text(summary(job, status, 'new fixture'))
        review = {'source_pdf': job['source_pdf'], 'source_sha256': job['source_sha256'], 'draft_sha256': h.digest(job['draft_path']), 'status': status}
        review.update({k: {'passed': True, 'notes': 'Fixture gate for state-machine test, not paper evidence.'} for k in ('correctness', 'completeness', 'final_quality')})
        path = self.workspace / 'state/review.json'
        path.write_text(json.dumps(review))
        return SimpleNamespace(**vars(self.args), draft=job['draft_path'], review=str(path), status=status)

    def test_success_preserves_old_and_history(self):
        args = self.candidate()
        out = r.commit(h, args)
        current = h.read_state(self.workspace)[str(self.pdf)]
        self.assertEqual(out['status'], 'COMMITTED')
        self.assertEqual(current['summary_path'], out['summary_path'])
        self.assertEqual(h.digest(current['summary_path']), current['summary_sha256'])
        self.assertEqual(Path(out['history_path']).read_bytes(), self.old_bytes)
        self.assertEqual(Path(self.old['summary_path']).read_bytes(), self.old_bytes)
        self.assertEqual(h.prepare(self.args)['status'], 'SKIPPED')

    def test_failed_gate_and_failed_task_preserve_old(self):
        args = self.candidate()
        review = json.loads(Path(args.review).read_text())
        review['completeness']['passed'] = False
        Path(args.review).write_text(json.dumps(review))
        with self.assertRaisesRegex(ValueError, 'completeness'):
            r.commit(h, args)
        self.unchanged()
        r.fail(h, SimpleNamespace(**vars(self.args), error='interrupted reader'))
        self.unchanged()
        resumed = r.prepare(h, self.args)
        self.assertEqual(resumed['status'], 'PENDING')
        self.assertEqual(resumed['result'], 'RESUMED')
        self.unchanged()

    def test_source_change_blocks_commit_and_resume(self):
        args = self.candidate()
        self.pdf.write_bytes(self.pdf.read_bytes() + b'\n% changed source\n')
        with self.assertRaisesRegex(ValueError, 'Source changed'):
            r.commit(h, args)
        with self.assertRaisesRegex(ValueError, 'Source changed'):
            r.prepare(h, self.args)
        self.unchanged()

    def test_duplicate_commit_and_prepare_are_idempotent(self):
        args = self.candidate()
        first = r.commit(h, args)
        published = (self.workspace / 'state/summary-manifest.jsonl').read_bytes()
        self.assertEqual(r.commit(h, args)['result'], 'SKIPPED_ALREADY_COMMITTED')
        self.assertEqual(r.prepare(h, self.args)['result'], 'SKIPPED_ALREADY_COMMITTED')
        self.assertEqual((self.workspace / 'state/summary-manifest.jsonl').read_bytes(), published)
        self.assertEqual(len(first['published_record']['previous_versions']), 1)

    def test_interruption_before_publication_resumes(self):
        args = self.candidate()
        real = h.atomic_write
        manifest = self.workspace / 'state/summary-manifest.jsonl'
        def interrupted(path, data):
            if path == manifest:
                raise SystemExit('simulated process death before pointer switch')
            real(path, data)
        with patch.object(h, 'atomic_write', side_effect=interrupted):
            with self.assertRaises(SystemExit):
                r.commit(h, args)
        self.unchanged()
        self.assertEqual(r.load(h, self.args)['status'], 'COMMITTING')
        self.assertEqual(r.prepare(h, self.args)['result'], 'RESUMED')
        self.assertEqual(r.commit(h, args)['status'], 'COMMITTED')

    def test_interruption_after_publication_reconciles(self):
        args = self.candidate()
        real = h.atomic_write
        journal = r.job_path(h, self.args)
        def interrupted(path, data):
            if path == journal and json.loads(data).get('status') == 'COMMITTED':
                raise SystemExit('simulated process death after pointer switch')
            real(path, data)
        with patch.object(h, 'atomic_write', side_effect=interrupted):
            with self.assertRaises(SystemExit):
                r.commit(h, args)
        published = (self.workspace / 'state/summary-manifest.jsonl').read_bytes()
        self.assertEqual(r.prepare(h, self.args)['result'], 'SKIPPED_ALREADY_COMMITTED')
        self.assertEqual((self.workspace / 'state/summary-manifest.jsonl').read_bytes(), published)
        self.assertEqual(Path(self.old['summary_path']).read_bytes(), self.old_bytes)

    def test_original_incremental_skip(self):
        self.assertEqual(h.prepare(self.args)['status'], 'SKIPPED')
        self.unchanged()
        plan = h.plan(SimpleNamespace(workspace=self.workspace, pdf=str(self.pdf), collection=[], limit=None))
        self.assertEqual(plan['skipped'], 1)

    def test_partial_does_not_automatically_promote(self):
        old = dict(self.old, status='PARTIAL')
        h.save_record(self.workspace, old)
        self.old = h.read_state(self.workspace)[str(self.pdf)]
        self.before = (self.workspace / 'state/summary-manifest.jsonl').read_bytes()
        args = self.candidate()
        with self.assertRaisesRegex(ValueError, 'PARTIAL coverage'):
            r.commit(h, args)
        self.unchanged()
        args = self.candidate('PARTIAL')
        out = r.commit(h, args)
        self.assertEqual(out['published_record']['status'], 'PARTIAL')

    def test_old_summary_edit_blocks_publication(self):
        args = self.candidate()
        Path(self.old['summary_path']).write_text('changed after prepare')
        with self.assertRaisesRegex(ValueError, 'Old summary changed'):
            r.commit(h, args)
        self.assertEqual((self.workspace / 'state/summary-manifest.jsonl').read_bytes(), self.before)

    def test_existing_unknown_index_fails_closed(self):
        index = self.pdf.parent.parent / 'summaries/index.md'
        index.write_text('Existing unknown-format summary index')
        with self.assertRaisesRegex(ValueError, 'index needs'):
            r.prepare(h, self.args)
        self.unchanged()
        self.assertEqual(index.read_text(), 'Existing unknown-format summary index')

    def test_tampered_draft_review_hash_rejected(self):
        args = self.candidate()
        Path(args.draft).write_text(Path(args.draft).read_text() + '\nchanged\n')
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            r.commit(h, args)
        self.unchanged()

if __name__ == '__main__':
    unittest.main(verbosity=2)
