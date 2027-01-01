import unittest
from job_pipeline.prose_policy import audit_prose, prepare_prose
class ProsePolicyTests(unittest.TestCase):
    def test_blocks(self):
        for text in ('hands-on work','Work — results','2020 – 2024','2020-2024','HIGH-VOLUME work','The candidate reported progress','Did not graduate'):
            self.assertTrue(audit_prose(text)['blocked'],text)
    def test_exact(self):
        text='RTX-5080, Wi-Fi, a-b@example.com, 555-123-4567, https://example.com/a-b'
        self.assertEqual(prepare_prose(text,['Wi-Fi']),text)
        self.assertFalse(audit_prose(text,['Wi-Fi'])['blocked'])
    def test_draft_only(self):
        self.assertEqual(prepare_prose('Built hands-on projects, 2020 - 2024'),'Built hands on projects, 2020 to 2024')
        self.assertEqual(prepare_prose('Did not graduate'),'Did not graduate')
