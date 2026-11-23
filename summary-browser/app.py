"""Browser for Hermes collections with persistent SQLite reading annotations."""
import argparse
import hashlib
import json
import mimetypes
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from vendor import markdown2

APP = Path(__file__).resolve().parent
RATINGS = ('未标注', '值得研究', '待细读', '一般', '暂不关注')


def empty_annotation():
    return {'rating': RATINGS[0], 'notes': '', 'updated_at': None, 'revision': 0}


class AnnotationConflict(Exception):
    pass


class AnnotationStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connect() as db:
            db.execute('''CREATE TABLE IF NOT EXISTS annotations (
                paper_key TEXT PRIMARY KEY,
                rating TEXT NOT NULL,
                notes TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                revision INTEGER NOT NULL
            )''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def all(self):
        with self.connect() as db:
            return {row['paper_key']: {k: row[k] for k in empty_annotation()}
                    for row in db.execute('SELECT * FROM annotations')}

    def get(self, key):
        with self.connect() as db:
            row = db.execute('SELECT * FROM annotations WHERE paper_key = ?', (key,)).fetchone()
            return {k: row[k] for k in empty_annotation()} if row else empty_annotation()

    def save(self, key, rating, notes, revision):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            old = db.execute('SELECT revision FROM annotations WHERE paper_key = ?', (key,)).fetchone()
            if (old['revision'] if old else 0) != revision:
                raise AnnotationConflict()
            annotation = {'rating': rating, 'notes': notes,
                          'updated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'revision': revision + 1}
            db.execute('''INSERT INTO annotations VALUES (?, ?, ?, ?, ?)
                          ON CONFLICT(paper_key) DO UPDATE SET rating=excluded.rating,
                          notes=excluded.notes, updated_at=excluded.updated_at, revision=excluded.revision''',
                       (key, rating, notes, annotation['updated_at'], annotation['revision']))
            return annotation


def annotation_key(name, meta):
    sha = meta.get('Source SHA256', '').strip().lower()
    if re.fullmatch(r'[0-9a-f]{64}', sha):
        return 'sha256:' + sha
    paper_id = meta.get('Paper ID', '').strip().casefold()
    return 'paper:' + paper_id if paper_id else 'path:' + name


class Library:
    def __init__(self, root, manifest=None):
        self.root = Path(root).resolve()
        self.lock = threading.Lock()
        self.signature = None
        self.records = {}
        self.manifest = Path(manifest) if manifest else None
        self.manifest_rows = []
        self.manifest_cache = {}
        self.warning = ""
        self.archives = {}

    def file(self, name):
        """Expose only collection summaries and papers, never metadata or hidden files."""
        if name in self.archives:
            return self.archives[name]
        parts = Path(name).parts
        if len(parts) < 3 or any(p.startswith('.') for p in parts):
            raise FileNotFoundError(name)
        if not ((parts[1] == 'summaries' and name.lower().endswith('.md')) or
                (parts[1] in ('papers', 'seeds') and name.lower().endswith('.pdf'))):
            raise FileNotFoundError(name)
        path = (self.root / name).resolve()
        if not path.is_relative_to(self.root / parts[0] / parts[1]) or not path.is_file():
            raise FileNotFoundError(name)
        return path

    def source(self, collection, value):
        if not value:
            return None
        # Source PDF metadata uses the collector's absolute path, not the container path.
        value = value.strip().strip('`')
        marker = f'/{collection}/'
        relative = value.split(marker, 1)[-1] if marker in value else value
        if Path(relative).is_absolute():
            return None
        if '/' not in relative:
            relative = 'papers/' + relative
        name = f'{collection}/{relative}'
        try:
            self.file(name)
            return '/files/' + quote(name)
        except (FileNotFoundError, OSError, ValueError):
            return None

    def snapshot(self):
        with self.lock:
            paths = sorted(p for p in self.root.glob('*/summaries/**/*.md')
                           if not any(x.startswith('.') for x in p.relative_to(self.root).parts))
            signature = []
            for path in paths:
                try:
                    checked = self.file(path.relative_to(self.root).as_posix())
                    stat = checked.stat()
                    signature.append((path, stat.st_mtime_ns, stat.st_size))
                except (OSError, ValueError):
                    continue
            manifest_signature = []
            for manifest in self.manifest_paths():
                try:
                    stat = manifest.stat()
                    manifest_signature.append((str(manifest), stat.st_ino, stat.st_mtime_ns, stat.st_size))
                except OSError:
                    manifest_signature.append((str(manifest), 'unavailable'))
            combined_signature = (signature, manifest_signature)
            if combined_signature == self.signature:
                return self.records
            records = {}
            for path, modified, _ in signature:
                try:
                    text = path.read_text(encoding='utf-8-sig')
                except (OSError, UnicodeError):
                    continue
                name = path.relative_to(self.root).as_posix()
                header = re.split(r'^##\s', text, maxsplit=1, flags=re.M)[0]
                # A compilation can contain many embedded "Title:" fields. Only
                # treat metadata immediately following the top heading as its own.
                has_metadata = re.match(r'\A\s*(?:#[ \t]+[^\n]+\n\s*)?Title:', text)
                meta = dict(re.findall(r'^([\w ][\w -]*):[ \t]*(.*)$', header, flags=re.M)) if has_metadata else {}
                heading = re.search(r'^#\s+(.+)$', text, flags=re.M)
                paper = 'Title' in meta
                title = meta.get('Title') or (heading.group(1) if heading else path.stem)
                records[name] = {
                    'id': name, 'collection': name.split('/')[0], 'title': title,
                    'authors': meta.get('Authors', ''), 'year': meta.get('Year', ''),
                    'status': meta.get('Summary status', ''), 'kind': 'paper' if paper else 'overview',
                    'modified': modified / 1e9, 'pdf': self.source(name.split('/')[0], meta.get('Source PDF')),
                    'raw': '/files/' + quote(name), 'meta': meta, '_text': text,
                    '_annotation_key': annotation_key(name, meta),
                    '_search': (title + '\n' + name + '\n' + text).casefold(),
                }
            self.select_versions(records)
            self.records, self.signature = records, combined_signature
            return records

    def manifest_paths(self):
        # Legacy first; task-local records override the same canonical source.
        local = set(self.root.glob('*/state/summary-manifest.jsonl'))
        local.update(p for p in self.manifest_cache if p != self.manifest)
        return ([self.manifest] if self.manifest else []) + sorted(local - {self.manifest})

    def select_versions(self, records):
        """Manifest commits publish versions; directory timestamps never publish revisions."""
        self.warning = ''
        merged = {}
        for manifest in self.manifest_paths():
            try:
                rows = [json.loads(line) for line in manifest.read_text().splitlines() if line.strip()]
                if not all(isinstance(row, dict) for row in rows):
                    raise ValueError('Invalid manifest row')
                # A local manifest owns only its collection, never another corpus.
                if manifest != self.manifest:
                    rows = [row for row in rows if Path(str(row.get('collection', ''))).name == manifest.parent.parent.name]
                self.manifest_cache[manifest] = rows
            except (OSError, ValueError):
                self.warning = '部分版本清单暂时无法读取；沿用已知提交记录，未登记修订稿不会自动发布。'
            for row in self.manifest_cache.get(manifest, []):
                collection = Path(str(row.get('collection') or '')).name
                source = str(row.get('source_pdf') or '')
                marker = '/' + collection + '/'
                relative = source.split(marker, 1)[-1]
                merged[(collection, relative)] = {**row, '_state_dir': str(manifest.parent)}
        self.manifest_rows = list(merged.values())
        self.archives = {}
        groups = {}
        for record in records.values():
            record['is_current'] = record['kind'] == 'overview'
            record['current_id'] = record['id'] if record['is_current'] else None
            record['version_source'] = 'untracked'
            groups.setdefault((record['collection'], record['_annotation_key']), []).append(record)
        managed = set()
        committed = {}

        def locate(row, version, collection):
            value = str(version.get('summary_path') or '')
            marker = '/' + collection + '/'
            name = collection + '/' + value.split(marker, 1)[1] if marker in value else value
            record = records.get(name)
            expected = version.get('summary_sha256')
            if record and (not expected or hashlib.sha256(self.file(name).read_bytes()).hexdigest() == expected):
                return record
            # The helper archives overwritten summaries outside the corpus. Expose
            # only a manifest-referenced, hash-verified file from its history folder.
            if not row.get('_state_dir') or not re.fullmatch(r'[0-9a-f]{64}', str(expected)):
                return None
            archive = (Path(row['_state_dir']) / 'history' / (Path(value).stem + '-' + expected[:12] + '.md')).resolve()
            if not archive.is_relative_to((Path(row['_state_dir']) / 'history').resolve()):
                return None
            try:
                data = archive.read_bytes()
                if hashlib.sha256(data).hexdigest() != expected:
                    return None
                text = data.decode('utf-8-sig')
            except (OSError, UnicodeError):
                return None
            name = collection + '/summaries/@history/' + expected + '.md'
            meta = dict(re.findall(r'^([\w ][\w -]*):[ \t]*(.*)$', re.split(r'^##\s', text, maxsplit=1, flags=re.M)[0], flags=re.M))
            record = {'id': name, 'collection': collection, 'title': meta.get('Title', Path(value).stem),
                      'authors': meta.get('Authors', ''), 'year': meta.get('Year', ''),
                      'status': version.get('status', ''), 'kind': 'paper', 'modified': archive.stat().st_mtime,
                      'pdf': self.source(collection, row.get('source_pdf')), 'raw': '/files/' + quote(name),
                      'meta': meta, '_text': text, '_annotation_key': annotation_key(name, meta),
                      '_search': text.casefold(), 'is_current': False, 'current_id': None}
            records[name] = record
            self.archives[name] = archive
            return record

        for row in self.manifest_rows:
            collection = Path(str(row.get('collection') or '')).name
            sha = row.get('source_sha256', '')
            key = (collection, 'sha256:' + sha)
            if not collection or not sha:
                continue
            managed.add(key)
            versions = []
            previous = row.get('previous_versions') or []
            if not isinstance(previous, list):
                previous = []
            candidates = ([row] if row.get('status') in ('SUMMARIZED', 'PARTIAL') else []) + list(reversed(previous))
            for version in candidates:
                if not isinstance(version, dict) or version.get('status') not in ('SUMMARIZED', 'PARTIAL'):
                    continue
                record = locate(row, version, collection)
                if record and record['id'] not in [v['id'] for v in versions]:
                    record['status'] = version['status']
                    record['version_source'] = 'manifest'
                    versions.append(record)
            if versions:
                committed[key] = versions
                groups.setdefault(key, [])
        for key, group in groups.items():
            papers = [r for r in group if r['kind'] == 'paper']
            if not papers and key in committed:
                papers = committed[key]
            if not papers:
                continue
            versions = committed.get(key, [])
            if key not in managed:
                # Compatibility for summaries outside this summarizer's manifest.
                versions = sorted((r for r in papers if '-revision-' not in r['id']),
                                  key=lambda r: (int(re.search(r'-v(\d+)', r['id']).group(1)) if re.search(r'-v(\d+)', r['id']) else 0,
                                                 r['modified'], r['id']), reverse=True)
            if not versions:
                continue
            current = versions[0]
            current['is_current'] = True
            version_info = [{'id': r['id'], 'schema': r['meta'].get('Schema version', ''),
                             'status': r['status'], 'modified': r['modified'], 'is_current': i == 0}
                            for i, r in enumerate(versions)]
            for record in papers + versions:
                record['current_id'] = current['id']
                record['_versions'] = version_info

    def get(self, name):
        record = self.snapshot().get(name)
        if record is None:
            # Distinguish a private, unreadable file from a missing document.
            with self.file(name).open('rb'):
                pass
            raise FileNotFoundError(name)
        return record


def public(record):
    return {k: v for k, v in record.items() if not k.startswith('_')}


def render(record):
    text = record['_text']
    if record['kind'] == 'paper':
        match = re.search(r'^##\s', text, flags=re.M)
        if match:
            text = text[match.start():]
    return str(markdown2.markdown(text, safe_mode='escape', extras=[
        'tables', 'fenced-code-blocks', 'strike', 'task_list', 'breaks',
    ]))


def handler(library, annotations):
    class Handler(BaseHTTPRequestHandler):
        def end_headers(self):
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy',
                             "default-src 'self'; script-src 'self'; style-src 'self'; "
                             "img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'self'")
            self.send_header('Cache-Control', 'no-cache')
            super().end_headers()

        def data(self, value, status=200):
            body = json.dumps(value, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_file(self, path, ranges=False):
            with path.open('rb') as source:
                size = path.stat().st_size
                start, end, partial = 0, size - 1, False
                request_range = self.headers.get('Range') if ranges else None
                if request_range:
                    match = re.fullmatch(r'bytes=(\d*)-(\d*)', request_range)
                    if not match or not any(match.groups()):
                        self.send_error(416)
                        return
                    first, last = match.groups()
                    start = int(first) if first else max(0, size - int(last))
                    end = min(int(last), size - 1) if first and last else size - 1
                    if start > end or start >= size:
                        self.send_response(416)
                        self.send_header('Content-Range', f'bytes */{size}')
                        self.send_header('Content-Length', '0')
                        self.end_headers()
                        return
                    partial = True
                self.send_response(206 if partial else 200)
                mime = mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
                if path.suffix == '.md':
                    mime = 'text/plain; charset=utf-8'
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(end - start + 1))
                if ranges:
                    self.send_header('Accept-Ranges', 'bytes')
                if partial:
                    self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
                self.end_headers()
                source.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = source.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

        def do_GET(self):
            url = urlsplit(self.path)
            query = parse_qs(url.query)
            try:
                if url.path == '/healthz':
                    self.data({'ok': True})
                elif url.path == '/api/documents':
                    records = [r for r in library.snapshot().values() if r['is_current']]
                    saved = annotations.all()
                    collection = query.get('collection', [''])[0]
                    kind = query.get('kind', [''])[0]
                    rating = query.get('rating', [''])[0]
                    terms = query.get('q', [''])[0].casefold().split()
                    result = []
                    for record in records:
                        annotation = saved.get(record['_annotation_key'], empty_annotation())
                        searchable = record['_search'] + '\n' + annotation['notes'].casefold()
                        if ((not collection or record['collection'] == collection)
                                and (not kind or record['kind'] == kind)
                                and (not rating or annotation['rating'] == rating)
                                and all(t in searchable for t in terms)):
                            result.append({**public(record), 'annotation': annotation})
                    self.data({'documents': result, 'total': len(records),
                               'collections': sorted({r['collection'] for r in records}),
                               'rating_options': RATINGS, 'warning': library.warning})
                elif url.path == '/api/document':
                    name = query.get('id', [''])[0]
                    record = library.get(name)
                    self.data({**public(record), 'html': render(record), 'rating_options': RATINGS,
                               'annotation': annotations.get(record['_annotation_key']),
                               'versions': record.get('_versions', [])})
                elif url.path.startswith('/files/'):
                    library.snapshot()
                    self.send_file(library.file(unquote(url.path[7:])), ranges=True)
                elif url.path in ('/', '/app.js', '/style.css'):
                    self.send_file(APP / 'static' / ('index.html' if url.path == '/' else url.path[1:]))
                else:
                    self.send_error(404)
            except PermissionError:
                self.log_error('Permission denied: %s', self.path)
                self.data({'error': '文件读取权限不足，请将容器的 LOCAL_UID / LOCAL_GID 设置为文献文件所有者的 UID / GID 后重新启动。'}, status=403)
            except (FileNotFoundError, IsADirectoryError, ValueError):
                self.send_error(404)
            except sqlite3.Error:
                self.log_error('Annotation database unavailable')
                self.data({'error': '标注数据库暂时无法读取，请检查数据目录的权限。'}, status=503)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def do_PUT(self):
            url = urlsplit(self.path)
            if url.path != '/api/annotation':
                self.send_error(404)
                return
            if self.headers.get_content_type() != 'application/json':
                self.data({'error': '请使用 JSON 格式保存标注。'}, status=415)
                return
            origin = self.headers.get('Origin')
            try:
                foreign_origin = origin and urlsplit(origin).netloc.lower() != self.headers.get('Host', '').lower()
            except ValueError:
                foreign_origin = True
            if foreign_origin:
                self.data({'error': '不允许跨站点保存标注。'}, status=403)
                return
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if size <= 0 or size > 128000:
                    self.data({'error': '标注请求大小不正确。'}, status=413)
                    return
                value = json.loads(self.rfile.read(size))
                if not isinstance(value, dict):
                    raise ValueError()
                rating, notes, revision = value.get('rating'), value.get('notes'), value.get('revision')
                if (rating not in RATINGS or not isinstance(notes, str) or len(notes) > 20000
                        or type(revision) is not int or revision < 0):
                    raise ValueError()
                name = parse_qs(url.query).get('id', [''])[0]
                record = library.get(name)
                saved = annotations.save(record['_annotation_key'], rating, notes, revision)
                self.data({'annotation': saved})
            except AnnotationConflict:
                self.data({'error': '标注已在其他页面更新。本次内容未覆盖，请保留批注后重新打开文章。'}, status=409)
            except (ValueError, UnicodeError):
                self.data({'error': '请选择有效标注；批注最多 20000 字。'}, status=400)
            except PermissionError:
                self.data({'error': '没有读取文章或写入标注数据库的权限，请检查挂载目录权限。'}, status=403)
            except (FileNotFoundError, IsADirectoryError):
                self.data({'error': '找不到对应的总结文件。'}, status=404)
            except sqlite3.Error:
                self.log_error('Annotation database write failed')
                self.data({'error': '标注保存失败，请检查数据库目录是否可写后重试。'}, status=503)
    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(os.environ.get('HERMES_COLLECTIONS_ROOT', '/mnt/data/research-collections')))
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--db', type=Path, default=Path(os.environ.get('ANNOTATIONS_DB', str(APP / 'state' / 'annotations.sqlite3'))))
    parser.add_argument('--manifest', type=Path, default=Path(os.environ.get('SUMMARY_MANIFEST', '/mnt/data/paper-summarizer/state/summary-manifest.jsonl')))
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error('--root must be an existing collection directory')
    annotations = AnnotationStore(args.db)
    server = ThreadingHTTPServer((args.host, args.port), handler(Library(args.root, args.manifest), annotations))
    print(f'Summary browser: http://{args.host}:{args.port} | data: {args.root.resolve()}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
