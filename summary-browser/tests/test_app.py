import io
import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock
from pathlib import Path
from urllib.parse import quote

from app import AnnotationConflict, AnnotationStore, Library, RATINGS, handler, render


class Connection:
    """Run the real HTTP parser/handler without requiring a listening socket."""
    def __init__(self, request):
        self.input = io.BytesIO(request)
        self.output = bytearray()

    def makefile(self, *args):
        return self.input

    def sendall(self, data):
        self.output.extend(data)


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.summary = self.root / 'collection' / 'summaries'
        self.summary.mkdir(parents=True)
        papers = self.root / 'collection' / 'papers'
        papers.mkdir()
        (papers / 'paper.pdf').write_bytes(b'%PDF-1.4 test document')
        (self.summary / 'paper.md').write_text(
            '# Paper Summary\n\nTitle: An Example Paper\nAuthors: A Researcher\n'
            'Year: 2025\nSource PDF: /old/location/collection/papers/paper.pdf\n'
            'Source SHA256: ' + 'a' * 64 + '\n'
            'Summary status: PARTIAL\n\n## Background\n\n中文检索 稀有关键词\n\n'
            '| Method | Score |\n|---|---|\n| Example | 12 |\n\n'
            '```python\nprint("test")\n```\n\n<script>alert(1)</script>\n', encoding='utf-8')
        (self.summary / 'README.md').write_text('# 索引\n\n[Paper](paper.md)', encoding='utf-8')
        self.library = Library(self.root)
        self.annotations = AnnotationStore(self.root / 'state' / 'annotations.sqlite3')

    def request(self, target, headers=None, method='GET', value=None, body=b''):
        if value is not None:
            body = json.dumps(value, ensure_ascii=False).encode()
        request_headers = {'Content-Type': 'application/json', 'Content-Length': str(len(body))} if method == 'PUT' else {}
        request_headers.update(headers or {})
        message = f'{method} {target} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n'
        for key, value in request_headers.items():
            message += f'{key}: {value}\r\n'
        connection = Connection((message + '\r\n').encode() + body)
        cls = handler(self.library, self.annotations)
        cls.log_message = lambda *args: None
        cls(connection, ('127.0.0.1', 1234), object())
        head, body = bytes(connection.output).split(b'\r\n\r\n', 1)
        lines = head.decode().split('\r\n')
        response_headers = dict(line.split(': ', 1) for line in lines[1:])
        return int(lines[0].split()[1]), response_headers, body

    def test_discovery_metadata_and_pdf_remap(self):
        records = self.library.snapshot()
        self.assertEqual(len(records), 2)
        paper = records['collection/summaries/paper.md']
        self.assertEqual(paper['title'], 'An Example Paper')
        self.assertEqual(paper['status'], 'PARTIAL')
        self.assertEqual(paper['pdf'], '/files/collection/papers/paper.pdf')
        self.assertEqual(records['collection/summaries/README.md']['kind'], 'overview')

    def test_full_text_search_and_filters(self):
        status, _, body = self.request('/api/documents?q=' + quote('中文检索 稀有关键词'))
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(len(data['documents']), 1)
        self.assertNotIn('_text', data['documents'][0])
        self.assertEqual(json.loads(self.request('/api/documents?kind=overview')[2])['documents'][0]['title'], '索引')
        self.assertEqual(json.loads(self.request('/api/documents?collection=missing')[2])['documents'], [])

    def test_markdown_tables_code_html_escaping_and_protocols(self):
        doc = self.library.snapshot()['collection/summaries/paper.md']
        html = render(doc)
        self.assertIn('<table>', html)
        self.assertIn('<pre>', html)
        self.assertNotIn('<script>', html)
        html = render({**doc, '_text': '[bad](javascript:alert(1))\n\n<img src=x onerror=alert(1)>'})
        self.assertNotIn('href="javascript:', html)
        self.assertNotIn('<img', html)

    def test_http_document_raw_assets_and_missing(self):
        status, headers, body = self.request('/api/document?id=collection/summaries/paper.md')
        self.assertEqual(status, 200)
        self.assertIn('script-src', headers['Content-Security-Policy'])
        self.assertIn('<h2>Background</h2>', json.loads(body)['html'])
        self.assertEqual(self.request('/files/collection/summaries/paper.md')[1]['Content-Type'], 'text/plain; charset=utf-8')
        for route in ['/', '/app.js', '/style.css', '/healthz']:
            self.assertEqual(self.request(route)[0], 200)
        self.assertEqual(self.request('/api/document?id=missing')[0], 404)

    def test_pdf_range_requests(self):
        status, headers, body = self.request('/files/collection/papers/paper.pdf', {'Range':'bytes=0-3'})
        self.assertEqual(status, 206)
        self.assertEqual(body, b'%PDF')
        self.assertEqual(headers['Content-Type'], 'application/pdf')
        self.assertEqual(headers['Content-Range'], 'bytes 0-3/22')
        self.assertEqual(self.request('/files/collection/papers/paper.pdf', {'Range':'bytes=999-'})[0], 416)
        self.assertEqual(self.request('/files/collection/papers/paper.pdf', {'Range':'bytes=-8'})[2], b'document')

    def test_scan_refresh_add_edit_delete(self):
        self.assertEqual(len(self.library.snapshot()), 2)
        path = self.summary / 'new.md'
        path.write_text('# Added')
        self.assertEqual(len(self.library.snapshot()), 3)
        path.write_text('# Changed content')
        self.assertEqual(self.library.snapshot()['collection/summaries/new.md']['title'], 'Changed content')
        path.unlink()
        self.assertEqual(len(self.library.snapshot()), 2)

    def test_seed_pdf_and_relative_source_paths(self):
        seeds = self.root / 'collection' / 'seeds'
        seeds.mkdir()
        (seeds / 'seed.pdf').write_bytes(b'%PDF-seed')
        self.assertEqual(self.library.source('collection', '/old/collection/seeds/seed.pdf'), '/files/collection/seeds/seed.pdf')
        self.assertEqual(self.library.source('collection', 'papers/paper.pdf'), '/files/collection/papers/paper.pdf')
        self.assertEqual(self.request('/files/collection/seeds/seed.pdf')[2], b'%PDF-seed')
        (seeds / 'request.json').write_text('{}')
        self.assertEqual(self.request('/files/collection/seeds/request.json')[0], 404)

    def test_restrict_file_access_and_symlinks(self):
        secret = self.root / 'private.md'
        secret.write_text('private')
        (self.summary / 'leak.md').symlink_to(secret)
        self.assertNotIn('collection/summaries/leak.md', self.library.snapshot())
        for path in ['../private.md', 'collection/summaries/../../private.md',
                     'collection/metadata/manifest.json', '.env', '/etc/passwd',
                     'collection/summaries/leak.md', 'collection/summaries/.hidden.md']:
            with self.subTest(path=path):
                self.assertEqual(self.request('/files/' + quote(path))[0], 404)

    def test_unreadable_summary_reports_permission_error_not_missing(self):
        # Model the bind mount as seen by a UID that cannot read 0600 files.
        with mock.patch.object(Path, 'read_text', side_effect=PermissionError()), \
                mock.patch.object(Path, 'open', side_effect=PermissionError()):
            status, _, body = self.request('/api/document?id=collection/summaries/paper.md')
        self.assertEqual(status, 403)
        self.assertIn('LOCAL_UID', json.loads(body)['error'])

    def test_unreadable_pdf_reports_permission_error(self):
        with mock.patch.object(Path, 'open', side_effect=PermissionError()):
            status, _, body = self.request('/files/collection/papers/paper.pdf')
        self.assertEqual(status, 403)
        self.assertIn('LOCAL_GID', json.loads(body)['error'])

    def annotate(self, rating='值得研究', notes='重要思路', revision=0, name='collection/summaries/paper.md'):
        return self.request('/api/annotation?id=' + quote(name), method='PUT',
                            value={'rating': rating, 'notes': notes, 'revision': revision})

    def test_annotation_defaults_save_update_and_persistence(self):
        name = 'collection/summaries/paper.md'
        source = (self.summary / 'paper.md').read_bytes()
        doc = json.loads(self.request('/api/document?id=' + name)[2])
        self.assertEqual(doc['annotation']['rating'], '未标注')
        self.assertEqual(doc['annotation']['revision'], 0)
        self.assertEqual(doc['rating_options'], list(RATINGS))
        status, _, body = self.annotate(notes='中文批注\n下一步验证这个想法')
        self.assertEqual(status, 200)
        saved = json.loads(body)['annotation']
        self.assertEqual(saved['revision'], 1)
        reopened = AnnotationStore(self.annotations.path)
        key = self.library.get(name)['_annotation_key']
        self.assertEqual(reopened.get(key), saved)
        status, _, body = self.annotate(rating='一般', notes='', revision=1)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['annotation']['revision'], 2)
        self.assertEqual(reopened.get(key)['notes'], '')
        self.assertEqual((self.summary / 'paper.md').read_bytes(), source)

    def test_annotation_shared_by_pdf_and_survives_summary_rename(self):
        self.assertEqual(self.annotate()[0], 200)
        new = self.root / 'another-collection' / 'summaries' / 'renamed.md'
        new.parent.mkdir(parents=True)
        new.write_text((self.summary / 'paper.md').read_text())
        name = new.relative_to(self.root).as_posix()
        doc = json.loads(self.request('/api/document?id=' + name)[2])
        self.assertEqual(doc['annotation']['notes'], '重要思路')
        (self.summary / 'paper.md').unlink()
        self.assertEqual(json.loads(self.request('/api/document?id=' + name)[2])['annotation']['rating'], '值得研究')
        new.write_text(new.read_text().replace('a' * 64, 'b' * 64))
        self.assertEqual(json.loads(self.request('/api/document?id=' + name)[2])['annotation']['rating'], '未标注')

    def test_compilation_does_not_inherit_first_paper_identity(self):
        self.annotate()
        (self.summary / 'ALL-SUMMARIES.md').write_text('# 全部摘要\n\n逐篇汇编。\n\n' + (self.summary / 'paper.md').read_text())
        doc = json.loads(self.request('/api/document?id=collection/summaries/ALL-SUMMARIES.md')[2])
        self.assertEqual(doc['kind'], 'overview')
        self.assertEqual(doc['title'], '全部摘要')
        self.assertEqual(doc['annotation']['rating'], '未标注')
        self.assertIsNone(doc['pdf'])

    def test_annotation_filters_and_notes_search(self):
        self.annotate(notes='独有批注关键词，计划复现实验')
        filtered = json.loads(self.request('/api/documents?rating=' + quote('值得研究'))[2])
        self.assertEqual(len(filtered['documents']), 1)
        self.assertEqual(filtered['documents'][0]['annotation']['notes'], '独有批注关键词，计划复现实验')
        found = json.loads(self.request('/api/documents?q=' + quote('独有批注关键词'))[2])
        self.assertEqual(len(found['documents']), 1)
        unrated = json.loads(self.request('/api/documents?rating=' + quote('未标注'))[2])
        self.assertEqual(unrated['documents'][0]['title'], '索引')

    def test_annotation_conflict_keeps_newer_edit(self):
        self.assertEqual(self.annotate(notes='新批注')[0], 200)
        status, _, body = self.annotate(notes='来自旧页面的批注')
        self.assertEqual(status, 409)
        self.assertIn('其他页面', json.loads(body)['error'])
        doc = json.loads(self.request('/api/document?id=collection/summaries/paper.md')[2])
        self.assertEqual(doc['annotation']['notes'], '新批注')

    def test_annotation_validation_and_missing_document(self):
        invalid = [[], {'rating': 'unknown', 'notes': '', 'revision': 0},
                   {'rating': '一般', 'notes': 42, 'revision': 0},
                   {'rating': '一般', 'notes': '字' * 20001, 'revision': 0},
                   {'rating': '一般', 'notes': '', 'revision': True},
                   {'rating': '一般', 'notes': '', 'revision': -1},
                   {'rating': '一般', 'notes': ''}]
        for value in invalid:
            with self.subTest(value=str(value)[:80]):
                self.assertEqual(self.request('/api/annotation?id=collection/summaries/paper.md', method='PUT', value=value)[0], 400)
        self.assertEqual(self.request('/api/annotation', method='PUT', body=b'not json')[0], 400)
        self.assertEqual(self.request('/api/annotation', method='PUT', body=b'null')[0], 400)
        self.assertEqual(self.request('/api/annotation', method='PUT', headers={'Content-Length':'128001'})[0], 413)
        self.assertEqual(self.annotate(name='missing')[0], 404)
        self.assertEqual(self.annotations.all(), {})

    def test_annotation_same_origin_json_only(self):
        path = '/api/annotation?id=collection/summaries/paper.md'
        value = {'rating': '一般', 'notes': '', 'revision': 0}
        self.assertEqual(self.request(path, method='PUT', headers={'Origin':'https://elsewhere.example'}, value=value)[0], 403)
        self.assertEqual(self.request(path, method='PUT', headers={'Origin':'http://[invalid'}, value=value)[0], 403)
        self.assertEqual(self.request(path, method='PUT', headers={'Content-Type':'text/plain'}, value=value)[0], 415)
        self.assertEqual(self.request(path, method='PUT', headers={'Origin':'http://localhost'}, value=value)[0], 200)

    def test_annotation_text_is_stored_literally_and_errors_are_reported(self):
        notes = '<script>alert(1)</script>\n\'; DROP TABLE annotations; --'
        self.assertEqual(self.annotate(notes=notes)[0], 200)
        self.assertEqual(next(iter(self.annotations.all().values()))['notes'], notes)
        with mock.patch.object(self.annotations, 'save', side_effect=sqlite3.OperationalError('read-only database')):
            status, _, body = self.annotate(revision=1)
        self.assertEqual(status, 503)
        self.assertIn('保存失败', json.loads(body)['error'])

    def test_concurrent_annotation_edits_do_not_overwrite_each_other(self):
        def write(note):
            try:
                self.annotations.save('same-paper', '值得研究', note, 0)
                return 'saved'
            except AnnotationConflict:
                return 'conflict'
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(write, ['first', 'second']))
        self.assertCountEqual(results, ['saved', 'conflict'])
        self.assertEqual(self.annotations.get('same-paper')['revision'], 1)


if __name__ == '__main__':
    unittest.main()
