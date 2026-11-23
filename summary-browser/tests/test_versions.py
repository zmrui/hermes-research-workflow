import hashlib
import json
from pathlib import Path
import test_app
from app import Library


class VersionTests(test_app.BrowserTests):
    # Reuse the HTTP fixture without inheriting its test cases below.
    def setUp(self):
        super().setUp()
        self.manifest = self.root / 'summary-manifest.jsonl'
        self.old = self.summary / 'paper.md'
        self.new = self.summary / 'paper-v2-revision-test.md'
        self.old_version = self.version(self.old)
        self.row = dict(self.old_version, collection='/host/collection', source_sha256='a'*64,
                        source_pdf='/host/collection/papers/paper.pdf')
        self.publish()
        self.library = Library(self.root, self.manifest)

    def version(self, path):
        return dict(summary_path='/host/collection/summaries/' + path.name,
                    summary_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), status='PARTIAL')

    def publish(self):
        self.manifest.write_text(json.dumps(self.row) + '\n')

    def papers(self):
        return json.loads(self.request('/api/documents?kind=paper')[2])['documents']

    def upgrade(self):
        self.new.write_text(self.old.read_text() + '\n## Problem\nNew argument\n')
        self.row.update(self.version(self.new), previous_versions=[self.old_version])
        self.publish()

    def test_uncommitted_revision_hidden_then_manifest_switch(self):
        self.new.write_text(self.old.read_text())
        self.assertEqual([p['id'] for p in self.papers()], ['collection/summaries/paper.md'])
        self.upgrade()
        self.assertEqual([p['id'] for p in self.papers()], ['collection/summaries/' + self.new.name])
        doc = json.loads(self.request('/api/document?id=collection/summaries/paper.md')[2])
        self.assertFalse(doc['is_current'])
        self.assertEqual(len(doc['versions']), 2)
        self.assertEqual(doc['current_id'], 'collection/summaries/' + self.new.name)

    def test_pending_and_bad_hash_keep_committed_previous(self):
        self.upgrade()
        self.row['status'] = 'PENDING'
        self.publish()
        self.assertEqual(self.papers()[0]['id'], 'collection/summaries/paper.md')
        self.row['status'] = 'SUMMARIZED'
        self.row['summary_sha256'] = '0'*64
        self.publish()
        self.assertEqual(self.papers()[0]['id'], 'collection/summaries/paper.md')

    def test_annotation_shared_and_conflict_across_versions(self):
        self.upgrade()
        old_url = '/api/annotation?id=collection/summaries/paper.md'
        new_id = 'collection/summaries/' + self.new.name
        value = dict(rating='值得研究', notes='article note', revision=0)
        self.assertEqual(self.request(old_url, method='PUT', value=value)[0], 200)
        doc = json.loads(self.request('/api/document?id='+new_id)[2])
        self.assertEqual(doc['annotation']['notes'], 'article note')
        self.assertEqual(self.request('/api/annotation?id='+new_id, method='PUT', value=value)[0], 409)
        self.assertEqual(self.papers()[0]['annotation']['notes'], 'article note')

    def test_malformed_manifest_keeps_last_good_commit(self):
        self.upgrade()
        selected = self.papers()[0]['id']
        self.manifest.write_text('{broken')
        self.assertEqual(self.papers()[0]['id'], selected)
        self.assertTrue(self.library.warning)

    def test_archive_history_is_hash_checked_and_accessible(self):
        self.upgrade()
        history = self.root / 'history'
        history.mkdir()
        archive = history / ('paper-' + self.old_version['summary_sha256'][:12] + '.md')
        archive.write_bytes(self.old.read_bytes())
        self.old.unlink()
        doc = json.loads(self.request('/api/document?id=collection/summaries/'+self.new.name)[2])
        archived = doc['versions'][1]['id']
        self.assertIn('@history', archived)
        self.assertEqual(self.request('/files/'+archived)[0], 200)
        self.assertEqual(self.request('/files/collection/summaries/@history/unregistered.md')[0], 404)

    def test_untracked_duplicates_grouped_without_publishing_revision(self):
        self.library = Library(self.root)
        (self.summary / 'paper-v2.md').write_text(self.old.read_text())
        self.new.write_text(self.old.read_text())
        self.assertEqual([p['id'] for p in self.papers()], ['collection/summaries/paper-v2.md'])

    def test_task_manifest_overrides_legacy_and_survives_bad_reload(self):
        self.papers()  # Cache legacy first.
        self.new.write_text(self.old.read_text() + '\nNew task-local version\n')
        local = self.root / 'collection/state/summary-manifest.jsonl'
        local.parent.mkdir()
        local.write_text(json.dumps(dict(self.row, **self.version(self.new), previous_versions=[self.old_version])))
        self.assertEqual(self.papers()[0]['id'], 'collection/summaries/' + self.new.name)
        local.write_text('{broken')
        self.assertEqual(self.papers()[0]['id'], 'collection/summaries/' + self.new.name)
        self.assertTrue(self.library.warning)

    def test_task_history_and_manifest_work_without_legacy(self):
        self.upgrade()
        local = self.root / 'collection/state/summary-manifest.jsonl'
        local.parent.mkdir()
        local.write_text(json.dumps(self.row))
        history = local.parent / 'history'
        history.mkdir()
        (history / ('paper-' + self.old_version['summary_sha256'][:12] + '.md')).write_bytes(self.old.read_bytes())
        self.old.unlink()
        self.library = Library(self.root)
        self.assertEqual(len(self.papers()), 1)
        doc = json.loads(self.request('/api/document?id=collection/summaries/' + self.new.name)[2])
        self.assertIn('@history', doc['versions'][1]['id'])
        self.assertEqual(self.request('/files/' + doc['versions'][1]['id'])[0], 200)

    def test_local_manifest_cannot_override_another_collection(self):
        local = self.root / 'foreign/state/summary-manifest.jsonl'
        local.parent.mkdir(parents=True)
        local.write_text(json.dumps(dict(self.row, status='PENDING', previous_versions=[])))
        self.assertEqual(self.papers()[0]['id'], 'collection/summaries/paper.md')

# Only the six new cases run in this class; the shared fixture's existing suite
# remains independently exercised in test_app.
for name in dir(test_app.BrowserTests):
    if name.startswith('test_') and name not in VersionTests.__dict__:
        setattr(VersionTests, name, None)
