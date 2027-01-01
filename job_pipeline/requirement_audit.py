"""Astra original public requirement evidence audit; exact served model unknown.

This is a deterministic review of explicit user-provided requirement and evidence
records. It does not infer qualifications, score applicant identities, or submit.
"""
from __future__ import annotations
import json
import re
from pathlib import Path

ID = re.compile(r'[A-Z][A-Z0-9_]{0,39}\Z')
MAX_BYTES = 512_000
MAX_ROWS = 500


def _unique_json(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def _id(value):
    if type(value) is not str or not ID.fullmatch(value):
        raise ValueError('invalid evidence or requirement ID')
    return value


def _shape(row, fields):
    if type(row) is not dict or set(row) != fields:
        raise ValueError('invalid record shape')


def audit(record):
    _shape(record, {'schema','requirements','evidence'})
    if type(record['schema']) is not int or record['schema'] != 1:
        raise ValueError('invalid schema')
    reqs, proofs = record['requirements'], record['evidence']
    if type(reqs) is not list or type(proofs) is not list or not reqs or len(reqs)>MAX_ROWS or len(proofs)>MAX_ROWS:
        raise ValueError('invalid row count')
    required = {}
    for row in reqs:
        _shape(row, {'id','kind'})
        key = _id(row['id'])
        if type(row['kind']) is not str or row['kind'] not in ('mandatory','preferred') or key in required:
            raise ValueError('invalid or duplicate requirement')
        required[key] = row['kind']
    seen = set()
    observations = {key: set() for key in required}
    for row in proofs:
        _shape(row, {'id','requirement_id','observation','verified'})
        key, target = _id(row['id']), _id(row['requirement_id'])
        if key in seen or key in required or target not in required or type(row['verified']) is not bool or type(row['observation']) is not str or row['observation'] not in ('supports','contradicts','unknown'):
            raise ValueError('invalid or duplicate evidence')
        seen.add(key)
        if row['verified']:
            observations[target].add(row['observation'])
    rows = []
    for key, kind in sorted(required.items()):
        found = observations[key]
        if 'supports' in found and 'contradicts' in found:
            state = 'conflicting'
        elif 'contradicts' in found:
            state = 'not_met'
        elif 'supports' in found:
            state = 'evidenced' if 'unknown' not in found else 'unknown'
        else:
            state = 'unknown'
        rows.append({'requirement_id':key,'kind':kind,'state':state})
    mandatory = [r['state'] for r in rows if r['kind']=='mandatory']
    decision = 'review_no_mandatory_requirements' if not mandatory else 'review_mandatory_evidence_complete' if all(x=='evidenced' for x in mandatory) else 'hold_mandatory_review'
    return {'schema':1,'status':decision,'requirements':rows,'submission_authorized':False,'employer_acceptance':False}


def audit_file(path: Path):
    with path.open('rb') as handle:
        raw = handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError('record too large')
    try:
        record = json.loads(raw, object_pairs_hook=_unique_json)
    except (UnicodeError, RecursionError, json.JSONDecodeError) as exc:
        raise ValueError('invalid JSON') from exc
    return audit(record)
