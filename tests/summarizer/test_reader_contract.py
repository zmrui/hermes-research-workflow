from pathlib import Path
import unittest
import test_explicit_revision as fixture


class ReaderContractTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.RevisionTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)

    def test_prepared_reader_preserves_identity_and_delegates_research_logic(self):
        h = fixture.h
        args = self.fixture.args
        job = h.revision_state.prepare(h, args)
        packet = h.reader_task(args)
        self.assertEqual(packet['output_schema']['properties']['source_pdf']['const'], job['source_pdf'])
        self.assertEqual(packet['output_schema']['properties']['source_sha256']['const'], job['source_sha256'])
        self.assertIn(job['extracted_text_path'], packet['context'])
        self.assertIn('research reasoning in SKILL.md is the authoritative task logic', packet['context'])
        self.assertIn('primary reasoning chain continuously', packet['context'])
        self.assertIn('Conditional claim-verification references are consulted only', packet['context'])
        self.assertNotIn('prior focus/conditions', packet['context'])
        self.assertNotIn('seven core questions', packet['context'])
        self.assertEqual(job['schema_version'], '3')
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

    def test_schema3_argument_sections_are_required_and_scoped(self):
        h = fixture.h
        job = h.revision_state.prepare(h, self.fixture.args)
        text = fixture.summary(job, 'SUMMARIZED', 'fixture')
        for parent, headings in h.ARGUMENT_HEADINGS.items():
            for heading in headings:
                with self.assertRaises(ValueError):
                    h.validate_summary(text.replace('### ' + heading, '### Missing'), job, 'SUMMARIZED')
        misplaced = text.replace('### Technical Challenges', '### Proposed Method', 1)
        with self.assertRaises(ValueError):
            h.validate_summary(misplaced, job, 'SUMMARIZED')

    def test_legacy_completed_summary_is_skipped_without_schema_upgrade(self):
        h = fixture.h
        job = h.job_for(self.fixture.pdf)
        old = dict(self.fixture.old)
        for schema in ('1', '2'):
            old['schema_version'] = schema
            self.assertTrue(h.completed(job, old))
            h.save_record(self.fixture.workspace, old)
            skipped = h.prepare(self.fixture.args)
            self.assertEqual(skipped['status'], 'SKIPPED')
            self.assertEqual(skipped['schema_version'], schema)
            self.assertEqual(skipped['summary_path'], old['summary_path'])
        old['source_sha256'] = 'changed'
        self.assertFalse(h.completed(job, old))

    def test_prepared_schema2_draft_remains_valid(self):
        h = fixture.h
        job = dict(self.fixture.old, schema_version='2')
        h.validate_summary(fixture.summary(job, 'SUMMARIZED', 'legacy'), job, 'SUMMARIZED')

    def test_earlier_schema3_motivation_heading_remains_compatible(self):
        h = fixture.h
        job = h.revision_state.prepare(h, self.fixture.args)
        text = fixture.summary(job, 'SUMMARIZED', 'fixture')
        h.validate_summary(text.replace('### Research Significance',
            '### Research Motivation and Significance'), job, 'SUMMARIZED')

    def test_compact_ai_role_requires_reasoning_and_single_valid_label(self):
        h = fixture.h
        job = h.revision_state.prepare(h, self.fixture.args)
        prefix = fixture.summary(job, 'SUMMARIZED', 'fixture').split(
            '## Structural Novelty Analysis')[0] + '## Structural Novelty Analysis\n'
        h.validate_summary(prefix + 'AI generates candidates; evaluation cost dominates (p. 1).\n'
            'Classification: LLM-amplified\n', job, 'SUMMARIZED')
        for body in ('Classification: Unclear\n', 'Role explanation only.\n',
                     'Explanation.\nClassification: Good\n',
                     'Explanation.\nClassification: Unclear\nClassification: LLM-amplified\n'):
            with self.assertRaises(ValueError):
                h.validate_summary(prefix + body, job, 'SUMMARIZED')
