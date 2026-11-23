import json
from pathlib import Path
from types import SimpleNamespace
import unittest
import test_explicit_revision as fixture


class ReaderContractTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.RevisionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

    def test_prepared_reader_preserves_identity_and_concise_required_structure(self):
        h = fixture.h
        args = self.fixture.args
        job = h.revision_state.prepare(h, args)
        packet = h.reader_task(args)
        self.assertEqual(packet['output_schema']['properties']['source_pdf']['const'], job['source_pdf'])
        self.assertEqual(packet['output_schema']['properties']['source_sha256']['const'], job['source_sha256'])
        self.assertIn(job['extracted_text_path'], packet['context'])
        self.assertIn('Structural Novelty Analysis remains REQUIRED', packet['context'])
        self.assertIn('separate argument maps and review notes are optional', packet['context'])
        self.assertIn('Do not re-extract usable text', packet['context'])
        self.assertEqual(job['schema_version'], '2')
        h.validate_summary(fixture.summary(job, 'SUMMARIZED', 'concise fixture'), job, 'SUMMARIZED')

    def test_structural_analysis_is_still_validated(self):
        h = fixture.h
        job = h.revision_state.prepare(h, self.fixture.args)
        text = fixture.summary(job, 'SUMMARIZED', 'fixture')
        for modified in (
            text.split('## Structural Novelty Analysis')[0],
            text.replace('### Broken or Weakened Prior Assumption', '### Removed'),
            text.replace('Classification: Unclear', 'Classification: Good'),
        ):
            with self.assertRaises(ValueError):
                h.validate_summary(modified, job, 'SUMMARIZED')
