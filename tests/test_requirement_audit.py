"""Astra requirement evidence controls; fictional records only."""
import json, tempfile, unittest
from pathlib import Path
from job_pipeline.requirement_audit import audit, audit_file
from job_pipeline.cli import build_parser

def fixture():
    return {'schema':1,'requirements':[{'id':'R_ONE','kind':'mandatory'},{'id':'R_TWO','kind':'preferred'}],'evidence':[{'id':'E_ONE','requirement_id':'R_ONE','observation':'supports','verified':True}]}

class RequirementAudit(unittest.TestCase):
    def test_explicit_review_only(self):
        r=audit(fixture());self.assertEqual(r['status'],'review_mandatory_evidence_complete');self.assertFalse(r['submission_authorized']);self.assertFalse(r['employer_acceptance']);self.assertEqual(r['requirements'][1]['state'],'unknown')
    def test_missing_unverified_conflicting(self):
        for value in (False,):
            f=fixture();f['evidence'][0]['verified']=value;self.assertEqual(audit(f)['status'],'hold_mandatory_review')
        for observation,state in [('contradicts','conflicting'),('unknown','unknown')]:
            f=fixture();f['evidence'].append({'id':'E_TWO','requirement_id':'R_ONE','observation':observation,'verified':True});r=audit(f);self.assertEqual(r['requirements'][0]['state'],state);self.assertEqual(r['status'],'hold_mandatory_review')
    def test_explicit_contradiction(self):
        f=fixture();f['evidence'][0]['observation']='contradicts';self.assertEqual(audit(f)['requirements'][0]['state'],'not_met')
    def test_duplicate_invalid_and_no_authority(self):
        for transform in (lambda f:f['requirements'].append(f['requirements'][0]),lambda f:f['evidence'].append(f['evidence'][0]),lambda f:f['evidence'][0].update(verified=1),lambda f:f['evidence'][0].update(id='R_ONE'),lambda f:f['evidence'][0].update(requirement_id='R_UNKNOWN'),lambda f:f.update(schema=True),lambda f:f.update(extra='secret')):
            f=fixture();transform(f);self.assertRaises(ValueError,audit,f)
    def test_file_and_cli(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'fictional.json';p.write_text(json.dumps(fixture()));self.assertEqual(audit_file(p),audit(fixture()));args=build_parser().parse_args(['requirement-audit','--input',str(p)]);self.assertEqual(args.input,p)
            p.write_text('{"schema":1,"schema":1}');self.assertRaises(ValueError,audit_file,p)

if __name__=='__main__':unittest.main()
