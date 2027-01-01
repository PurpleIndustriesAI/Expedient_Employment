"""Astra A2 installed package resource and runtime custody controls."""
import json, os, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from job_pipeline import runtime_paths as rp
from job_pipeline.cli import command_agent_demo, command_demo, load_profile
ROOT=Path(__file__).resolve().parents[1]
class RuntimeResourcesA2(unittest.TestCase):
 def test_exact_shipped_resources_and_no_unknown_name(self):
  for name in rp.RESOURCE_NAMES:
   p=rp.resource_path(name); self.assertTrue(p.is_file())
   source=(ROOT/'tests/fixtures'/name) if name.startswith('sample_') else ROOT/'config'/name
   if source.is_file(): self.assertEqual(source.read_bytes(),p.read_bytes())
  with self.assertRaises(ValueError): rp.resource_path('../profile.json')
 def test_installed_workspace_is_separate_and_absolute(self):
  with tempfile.TemporaryDirectory() as temp:
   top=Path(temp); origin=top/'site-packages'; origin.mkdir(); local=top/'local';
   with patch.object(rp,'checkout_root',return_value=None), patch.object(rp,'source_root',return_value=origin), patch.object(rp.sys,'platform','linux'), patch.dict(os.environ,{'XDG_DATA_HOME':str(local)},clear=True):
    self.assertEqual(rp.workspace_root(),local/'expedient-employment')
    with patch.dict(os.environ,{'EXPEDIENT_WORKSPACE_ROOT':str(origin/'wrong')},clear=False):
     with self.assertRaises(ValueError):rp.workspace_root()
    with patch.dict(os.environ,{'EXPEDIENT_WORKSPACE_ROOT':'relative'},clear=False):
     with self.assertRaises(ValueError):rp.workspace_root()
 def test_demo_uses_fictional_packaged_profile_even_if_local_user_profile_invalid(self):
  with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,{},clear=True):
   root=Path(temp);(root/'config').mkdir(); p=root/'config/profile.json';p.write_text('{')
   with self.assertRaises(ValueError):load_profile(root)
   self.assertEqual(command_demo(SimpleNamespace(),root),0)
   self.assertEqual(p.read_text(),'{')
   self.assertTrue((root/'data/demo.sqlite3').is_file())
 def test_no_match_agent_demo_holds_without_draft_or_submit(self):
  with tempfile.TemporaryDirectory() as temp,patch('job_pipeline.cli.score_jobs'):
   root=Path(temp)
   with patch('job_pipeline.cli.ApplicationAgent.prepare') as prepare:
    self.assertEqual(command_agent_demo(SimpleNamespace(resume=None),root),0);prepare.assert_not_called()
   receipt=json.loads((root/'reports/agent_demo.json').read_text());self.assertEqual(receipt['agent_c']['status'],'no_match');self.assertFalse(receipt['external_submission_performed'])
