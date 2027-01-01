"""Astra public app source boundary controls; synthetic fixtures only."""
import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from job_pipeline.cli import load_profile, _local_config
from job_pipeline.runtime_paths import resource_path
ROOT=Path(__file__).resolve().parents[1]
class PublicAppPrivacy(unittest.TestCase):
 def test_source_examples_are_neutral_and_package_allowlist_is_explicit(self):
  with patch.dict(os.environ, {},clear=True):
   p=load_profile(ROOT)
  self.assertEqual(p['candidate']['target_roles'],[])
  self.assertFalse(p['source']['contact_details_included'])
  self.assertEqual(json.loads((ROOT/'config/searches.example.json').read_text())['queries'],[])
  self.assertFalse((ROOT/'config/profile.json').exists())
  self.assertFalse((ROOT/'config/searches.json').exists())
  builder=(ROOT/'gui/electron-builder.yml').read_text()
  self.assertNotIn('"*.json"',builder)
  self.assertIn('"profile.example.json"',builder)
  self.assertIn('"searches.example.json"',builder)
 def test_private_config_source_only_and_no_fallback_after_invalid_user_file(self):
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'profile.json'
   with patch.dict(os.environ, {'EXPEDIENT_PRIVATE_CONFIG_DIR':temp},clear=True):
    self.assertEqual(_local_config(ROOT,'profile'),resource_path('profile.example.json'))
    p.write_text('{')
    self.assertEqual(_local_config(ROOT,'profile'),p)
    with self.assertRaises(ValueError): load_profile(ROOT)
 def test_optional_browser_secret_path_not_needed_with_explicit_fixture_token(self):
  from job_pipeline.integrations.agent_web_browser import AgentWebBrowserClient
  with patch.dict(os.environ,{},clear=True):
   self.assertEqual(AgentWebBrowserClient(token='a'*64)._load_token(),'a'*64)
