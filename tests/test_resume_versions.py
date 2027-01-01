"""Fictional document lineage fixtures; no candidate data."""
import copy
import hashlib
import json
import unittest
from job_pipeline import resume_versions as R

J="1"*64
P="2"*64
P2="3"*64
A=b"Fictional document A"
B=b"Fictional document B"
V=b"Fictional preview A"
W=b"Fictional preview B"
S=b'{"fictional":"source"}'
D=b'{"fictional":"design"}'
ENGINE="4"*64

def append(chain=None, **kw):
    chain=[] if chain is None else chain
    args=dict(expected_tip=chain[-1]["version_ref"] if chain else None,job_ref=J,
              profile_ref=P,artifact=A,preview=V,format="pdf",source=S,design=D,
              source_format="json",renderer_ref=ENGINE)
    args.update(kw)
    return R.append_version(chain,**args)

def binding(chain, **kw):
    args=dict(expected_tip=chain[-1]["version_ref"],job_ref=J,current_profile_ref=P,
              artifact=A,preview=V,format="pdf",source=S,design=D,
              source_format="json",renderer_ref=ENGINE)
    args.update(kw)
    return R.review_binding(chain,**args)

class Versions(unittest.TestCase):
    def test_create_metadata_only(self):
        chain=append();row=chain[0]
        self.assertEqual(row["artifact_sha256"],hashlib.sha256(A).hexdigest())
        self.assertEqual(row["preview_sha256"],hashlib.sha256(V).hexdigest())
        for payload in (A,V,S,D):self.assertNotIn(payload,R.export_manifest(chain))
        self.assertEqual(row["revision"],1)
    def test_append_does_not_mutate_parent(self):
        old=append();before=copy.deepcopy(old)
        newer=append(old,artifact=B,preview=W)
        self.assertEqual(old,before);self.assertEqual(newer[0],before[0])
        newer[0]["revision"]=999;self.assertEqual(old,before)
    def test_stale_head_held(self):
        with self.assertRaisesRegex(R.VersionError,"stale version head"):append(append(),expected_tip=None)
    def test_cross_job_held(self):
        with self.assertRaisesRegex(R.VersionError,"different target job"):append(append(),job_ref="f"*64)
    def test_profile_change_rechecks_review(self):
        chain=append(append(),profile_ref=P2,artifact=B,preview=W)
        with self.assertRaisesRegex(R.VersionError,"stale profile"):binding(chain,artifact=B,preview=W)
        self.assertEqual(binding(chain,current_profile_ref=P2,artifact=B,preview=W)["state"],"exact_bytes_match")
    def test_restore_appends_preserves_history(self):
        old=append();new=append(old,artifact=B,preview=W)
        restored=append(new,restore_ref=old[0]["version_ref"])
        self.assertEqual(restored[:2],new)
        self.assertEqual(restored[-1]["artifact_sha256"],old[0]["artifact_sha256"])
        self.assertNotEqual(restored[-1]["version_ref"],old[0]["version_ref"])
        self.assertEqual(restored[-1]["restore_ref"],old[0]["version_ref"])
    def test_restore_wrong_payload_or_profile_held(self):
        old=append();ref=old[0]["version_ref"]
        for args in ({"artifact":B},{"profile_ref":P2},{"preview":W},{"format":"docx"},{"source":b"other"},{"design":b"other"},{"renderer_ref":"5"*64},{"source_format":"yaml"}):
            with self.subTest(args=args),self.assertRaisesRegex(R.VersionError,"restore content mismatch"):
                append(old,restore_ref=ref,**args)
    def test_restore_unknown_held(self):
        with self.assertRaisesRegex(R.VersionError,"unknown restore source"):append(append(),restore_ref="f"*64)
    def test_manifest_roundtrip(self):
        chain=append(append(),artifact=B,preview=W)
        self.assertEqual(R.import_manifest(R.export_manifest(chain),expected_job_ref=J),chain)
    def test_import_cross_job(self):
        with self.assertRaisesRegex(R.VersionError,"different target job"):R.import_manifest(R.export_manifest(append()),expected_job_ref="f"*64)
    def test_import_tampered_identity(self):
        chain=append();chain[0]["artifact_sha256"]="9"*64
        data=json.dumps({"schema":1,"versions":chain}).encode()
        with self.assertRaisesRegex(R.VersionError,"version integrity mismatch"):R.import_manifest(data,expected_job_ref=J)
    def test_import_extra_fields_or_duplicate(self):
        chain=append();chain[0]["name"]="fictional example"
        for data in (json.dumps({"schema":1,"versions":chain}).encode(),b'{"schema":1,"schema":1,"versions":[]}'):
            with self.subTest(data=data),self.assertRaises(R.VersionError):R.import_manifest(data,expected_job_ref=J)
    def test_import_invalid_type_number_and_size(self):
        for data in (b'{"schema":true,"versions":[]}',b'{"schema":NaN,"versions":[]}',b'[]',b'{"schema":'+b'9'*5000+b',"versions":[]}',b'x'*(R.MAX_MANIFEST+1),b'\xff'):
            with self.subTest(size=len(data)),self.assertRaises(R.VersionError):R.import_manifest(data,expected_job_ref=J)
    def test_review_exact_match_is_not_authority(self):
        self.assertFalse(binding(append())["publication_or_submission_authority"])
    def test_review_changed_preview_or_artifact_or_format(self):
        for args in ({"preview":W},{"artifact":B},{"format":"docx"}):
            with self.subTest(args=args),self.assertRaisesRegex(R.VersionError,"document or preview changed"):binding(append(),**args)
    def test_review_stale_tip(self):
        chain=append();newer=append(chain,artifact=B,preview=W)
        with self.assertRaisesRegex(R.VersionError,"stale version head"):binding(newer,expected_tip=chain[0]["version_ref"])
    def test_reject_bytes_and_ref_shape(self):
        for args in ({"artifact":b""},{"preview":bytearray(V)},{"artifact":b"x"*(R.MAX_DOCUMENT+1)},{"job_ref":"person@example.test"},{"format":True},{"restore_ref":{}},{"restore_ref":object()}):
            with self.subTest(keys=list(args)),self.assertRaises(R.VersionError):append(**args)
    def test_parent_and_order_bound(self):
        chain=append(append(),artifact=B,preview=W);chain.reverse()
        with self.assertRaisesRegex(R.VersionError,"invalid revision"):R.validate_chain(chain)
    def test_duplicate_chain_rows_held(self):
        chain=append();chain.append(dict(chain[0]))
        with self.assertRaisesRegex(R.VersionError,"invalid revision"):R.validate_chain(chain)
    def test_source_design_and_renderer_independent_binding(self):
        row=append()[0]
        self.assertEqual(row["source_sha256"],hashlib.sha256(S).hexdigest())
        self.assertEqual(row["design_sha256"],hashlib.sha256(D).hexdigest())
        self.assertEqual(row["renderer_ref"],ENGINE)
    def test_same_pdf_changed_source_or_design_holds(self):
        for args in ({"source":b"other"},{"design":b"other"},{"renderer_ref":"5"*64},{"source_format":"yaml"}):
            with self.subTest(args=args),self.assertRaisesRegex(R.VersionError,"source design or renderer changed"):binding(append(),**args)
    def test_structured_source_format_strict(self):
        for value in (True,"text","YAML"):
            with self.subTest(value=value),self.assertRaisesRegex(R.VersionError,"invalid source format"):append(source_format=value)
    def test_source_change_creates_distinct_even_if_artifact_same(self):
        before=append();after=append(before,source=b"other")
        self.assertEqual(before[0]["artifact_sha256"],after[-1]["artifact_sha256"])
        self.assertNotEqual(before[0]["version_ref"],after[-1]["version_ref"])
    def test_review_requires_explicit_canonical_job_reference(self):
        for ref in (None, "", "F"*64, "1"*63, True, [], object()):
            with self.subTest(kind=type(ref).__name__),self.assertRaisesRegex(R.VersionError,"invalid reference"):
                binding(append(),job_ref=ref)
    def test_review_other_valid_job_reference_held(self):
        for ref in ("a"*64, "0"*64):
            with self.subTest(ref=ref),self.assertRaisesRegex(R.VersionError,"different target job"):
                binding(append(),job_ref=ref)
    def test_review_exact_target_remains_valid_and_non_authorizing(self):
        chain=append();r=binding(chain,job_ref=J)
        self.assertEqual(r["job_ref"],J)
        self.assertEqual(r["version_ref"],chain[-1]["version_ref"])
        self.assertEqual(r["state"],"exact_bytes_match")
        self.assertFalse(r["publication_or_submission_authority"])
    def test_alias_key_rejected_before_hash_or_equality(self):
        class Alias:
            calls = 0
            def __hash__(self):
                type(self).calls += 1
                return hash("schema")
            def __eq__(self, other):
                type(self).calls += 1
                return other == "schema"
        row=append()[0];row[Alias()]=row.pop("schema");Alias.calls=0
        for action in (lambda: R.validate_chain([row]),lambda: R.export_manifest([row]),
                       lambda: append([row],expected_tip=None),
                       lambda: R.review_binding([row],expected_tip=row["version_ref"],job_ref=J,
                           current_profile_ref=P,artifact=A,preview=V,format="pdf",source=S,
                           design=D,source_format="json",renderer_ref=ENGINE)):
            with self.assertRaisesRegex(R.VersionError,"invalid version fields"):action()
            self.assertEqual(Alias.calls,0)
    def test_string_subclass_and_numeric_keys_rejected(self):
        class StringAlias(str): pass
        for key in (StringAlias("schema"),1,True,None,("schema",)):
            row=append()[0];row[key]=row.pop("schema")
            with self.subTest(key_type=type(key).__name__),self.assertRaisesRegex(R.VersionError,"invalid version fields"):
                R.export_manifest([row])
    def test_nested_values_are_exact_types_and_do_not_raise_raw_type_error(self):
        for field,value in (("format",[]),("source_format",{}),("parent_ref",{}),("restore_ref",[]),
                            ("artifact_sha256",{}),("schema",True),("revision",True)):
            row=append()[0];row[field]=value
            with self.subTest(field=field),self.assertRaises(R.VersionError):
                R.export_manifest([row])
    def test_exact_string_keys_and_prior_job_boundary_remain_valid(self):
        c=append();self.assertEqual(R.import_manifest(R.export_manifest(c),expected_job_ref=J),c)
        self.assertFalse(binding(c)["publication_or_submission_authority"])
        with self.assertRaisesRegex(R.VersionError,"invalid reference"):binding(c,job_ref=None)
    def test_limit(self):
        c=[]
        for i in range(R.MAX_VERSIONS):c=append(c,artifact=str(i).encode())
        with self.assertRaisesRegex(R.VersionError,"version limit reached"):append(c)

if __name__=="__main__":unittest.main()
