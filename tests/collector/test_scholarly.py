import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

path = Path(os.environ.get('SCHOLARLY_HELPER', str(Path(__file__).resolve().parents[2] / 'profiles/collector/skills/research/research-collector/scripts/search_scholarly.py')))
spec = importlib.util.spec_from_file_location('scholarly', path)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def provenance(r, provider):
    r['metadata_sources'] = [{'provider': provider, 'record_url': r['canonical_url']}]
    r['abstract_sources'] = r['metadata_sources'][:] if r['abstract'] else []
    return r


class ScholarlyTests(unittest.TestCase):
    def test_crossref_is_publication_evidence_not_peer_review_certification(self):
        r = m.crossref({'DOI': 'https://doi.org/10.1145/EXAMPLE', 'title': ['A paper'],
            'type': 'proceedings-article', 'container-title': ['Example conference'],
            'abstract': '<jats:p>First <jats:italic>result</jats:italic>.</jats:p>',
            'author': [{'given': 'A', 'family': 'Author'}], 'published': {'date-parts': [[2025]]}})
        self.assertEqual(r['doi'], '10.1145/example')
        self.assertEqual(r['publication_stage'], 'published_candidate')
        self.assertEqual(r['peer_review_status'], 'unverified')
        self.assertIn('result', r['abstract'])
        self.assertEqual(r['retrieval_status'], 'metadata_only')
        self.assertIsNone(r['local_path'])

    def test_abstract_enrichment_merges_exact_doi_without_inventing_text(self):
        a = provenance(m.crossref({'DOI': '10.1109/EXAMPLE', 'title': ['Original title']}), 'crossref')
        b = provenance(m.semantic({'title': 'Original title', 'externalIds': {'DOI': '10.1109/example'},
                                  'abstract': 'The API supplied this abstract.'}), 'semantic-scholar')
        r = m.merge_records([a, b])[0]
        self.assertEqual(r['abstract'], 'The API supplied this abstract.')
        self.assertEqual(r['abstract_sources'][0]['provider'], 'semantic-scholar')
        self.assertEqual(len(r['metadata_sources']), 2)
        self.assertEqual(r['download_policy'], 'metadata_only')
        empty = m.merge_records([provenance(m.crossref({'DOI': '10.1145/no-abstract'}), 'crossref')])[0]
        self.assertIsNone(empty['abstract'])

    def test_distinct_dois_are_not_collapsed_by_title(self):
        rows = [provenance(m.crossref({'DOI': d, 'title': ['Identical title']}), 'crossref')
                for d in ('10.1145/one', '10.1145/two')]
        self.assertEqual(len(m.merge_records(rows)), 2)

    def test_targeting_both_publishers_does_not_spend_cap_only_on_ieee(self):
        rows = [provenance(m.crossref({'DOI': d, 'title': [d]}), 'crossref')
                for d in ('10.1109/one', '10.1109/two', '10.1145/one', '10.1145/two')]
        chosen = m.select_records(rows, 2, 'both')
        self.assertEqual({r['publisher_group'] for r in chosen}, {'ieee', 'acm'})

    def test_natural_language_apostrophe_does_not_abort_arxiv_route(self):
        args = types.SimpleNamespace(doi=None, query="LLM's scheduling", max_per_api=2)
        calls = m.requests_for('arxiv', args)
        self.assertIn('all:"scheduling"', calls[0][1]['search_query'])

    def test_openalex_abstract_reconstruction_and_publisher_download_exclusion(self):
        r = m.openalex({'id': 'https://openalex.org/W1', 'title': 'A paper',
            'doi': 'https://doi.org/10.1145/example',
            'abstract_inverted_index': {'world': [1], 'Hello': [0]},
            'primary_location': {'is_published': True, 'source': {'type': 'conference', 'display_name': 'Conf'}},
            'locations': [{'is_oa': True, 'pdf_url': 'https://dl.acm.org/doi/pdf/10.1145/example'},
                          {'is_oa': True, 'pdf_url': 'https://arxiv.org/pdf/2403.11446'}]})
        self.assertEqual(r['abstract'], 'Hello world')
        self.assertEqual(len(r['public_pdf_candidates']), 1)
        self.assertTrue(r['public_pdf_candidates'][0]['requires_verification'])
        self.assertEqual(r['retrieval_status'], 'metadata_only')

    def test_no_publisher_site_requests_are_possible(self):
        for u in ('https://ieeexplore.ieee.org/stamp/stamp.jsp',
                  'https://dl.acm.org/doi/pdf/example', 'https://www.computer.org/file.pdf',
                  'https://doi.org/10.1145/example'):
            self.assertFalse(m.candidate_url(u))
        with tempfile.TemporaryDirectory() as d:
            client = m.Client(Path(d), 3)
            with self.assertRaisesRegex(ValueError, 'metadata API hosts'):
                client.get('crossref', 'https://dl.acm.org/', {})
            self.assertEqual(client.events, [])

    def test_request_budget_and_provider_failure_preserve_other_sources(self):
        args = types.SimpleNamespace(doi=None, query='topic', publisher='any', providers=list(m.PROVIDERS),
                                     max_per_api=2, request_budget=5)
        def fake_get(client, provider, endpoint, params):
            if provider == 'semantic-scholar':
                raise ValueError('HTTP 429')
            event = {'request_url': endpoint, 'finished_at': m.utc(), 'raw_path': 'fixture', 'http_status': 200}
            client.events.append(event)
            if provider == 'crossref':
                body = {'message': {'items': [{'DOI': '10.1145/example', 'title': ['Published'],
                    'type': 'journal-article', 'container-title': ['Journal']}]}}
            elif provider == 'openalex':
                body = {'results': []}
            else:
                return b'<feed xmlns="http://www.w3.org/2005/Atom"/>', event
            return json.dumps(body).encode(), event
        with tempfile.TemporaryDirectory() as d:
            args.output_dir = Path(d) / 'run'
            with patch.object(m.Client, 'get', fake_get), patch('builtins.print'):
                self.assertEqual(m.run(args), 0)
            result = json.loads((args.output_dir / 'api-manifest.json').read_text())
            self.assertEqual(result['normalized_unique_records'], 1)
            self.assertEqual(result['errors'][0]['provider'], 'semantic-scholar')
            self.assertEqual(result['pdfs_downloaded'], 0)
            self.assertTrue((args.output_dir / 'api-records.jsonl').exists())
            client = m.Client(Path(d), 1)
            client.events.append({})
            with self.assertRaisesRegex(ValueError, 'budget exhausted'):
                client.get('crossref', 'https://api.crossref.org/works', {})

    def test_arxiv_is_preprint_even_with_author_supplied_journal_reference(self):
        body = b'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:x="http://arxiv.org/schemas/atom">
        <entry><id>http://arxiv.org/abs/2403.11446v1</id><title>Paper</title><published>2024-03-18</published>
        <summary>Actual abstract.</summary><x:journal_ref>Some conference</x:journal_ref>
        <link title="pdf" href="http://arxiv.org/pdf/2403.11446v1"/></entry></feed>'''
        r = m.parse_response('arxiv', body, False)[0]
        self.assertEqual(r['publication_stage'], 'preprint')
        self.assertEqual(r['peer_review_status'], 'unverified')
        self.assertEqual(r['arxiv_id'], '2403.11446')


if __name__ == '__main__':
    unittest.main(verbosity=2)
