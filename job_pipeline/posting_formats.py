"""Posting format evidence and private receipt reconciliation.
Astra source worker; exact served model unavailable. No renderer, network,
submission, approval, file persistence or native issuer is implemented here.
"""
from __future__ import annotations
import hashlib
import json
import os
import stat
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from . import resume_versions as versions

FORMATS = frozenset({'pdf','doc','docx','html','link','form'})
FILE_FORMATS = frozenset({'pdf','doc','docx','html'})
STATES = frozenset({'requested','accepted','preferred','unknown'})
SOURCE_KINDS = frozenset({'posting','application_form','employer_instruction'})
TOKENS = {
    'pdf':'pdf','.pdf':'pdf','application/pdf':'pdf',
    'doc':'doc','.doc':'doc','application/msword':'doc',
    'docx':'docx','.docx':'docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document':'docx',
    'html':'html','.html':'html','.htm':'html','text/html':'html',
    'link':'link','url':'link','form':'form',
}

class FormatError(ValueError):
    """Invalid format evidence. Error messages never include private content."""

def need(ok, message):
    if not ok: raise FormatError(message)

def shape(value, keys):
    need(type(value) is dict and all(type(k) is str for k in value) and set(value)==set(keys.split()), 'invalid record shape')
    return value

def ref(value):
    need(type(value) is str and versions.DIGEST.fullmatch(value) is not None,'invalid reference')
    return value

def timestamp(value):
    need(type(value) is str and len(value)==20,'invalid observation time')
    try: parsed=datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ')
    except ValueError:raise FormatError('invalid observation time') from None
    need(parsed.strftime('%Y-%m-%dT%H:%M:%SZ')==value,'invalid observation time')
    return value

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')).hexdigest()

def job_reference(job_id, canonical_posting_url):
    need(type(job_id) is str and 0<len(job_id)<=256 and type(canonical_posting_url) is str and 0<len(canonical_posting_url)<=4096,'invalid posting identity')
    return digest({'job_id':job_id,'posting_url':canonical_posting_url})

def normalize_explicit_tokens(tokens):
    """Return unknown for unsupported/wildcard tokens, never silently discard them."""
    need(type(tokens) is list and len(tokens)<=32 and all(type(x) is str for x in tokens),'invalid format token list')
    values=[TOKENS.get(x.strip().lower()) for x in tokens]
    if not values or any(x is None for x in values):return {'state':'unknown','formats':[]}
    return {'state':'observed','formats':sorted(set(values))}

def _formats(value):
    need(type(value) is list and len(value)<=len(FORMATS) and all(type(x) is str and x in FORMATS for x in value),'invalid format list')
    need(len(value)==len(set(value)),'duplicate format')
    return set(value)

def _observations(rows, job_ref):
    need(type(rows) is list and len(rows)<=32,'invalid observation list')
    grouped={k:[] for k in STATES}; seen=set(); clean=[]
    for row in rows:
        shape(row,'job_ref source_ref evidence_sha256 source_kind state formats observed_at'); timestamp(row['observed_at'])
        need(ref(row['job_ref'])==job_ref,'different posting');ref(row['source_ref']);ref(row['evidence_sha256'])
        need(type(row['source_kind']) is str and row['source_kind'] in SOURCE_KINDS,'invalid source kind')
        st=row['state'];need(type(st) is str and st in STATES,'invalid observation state');fm=_formats(row['formats'])
        need(bool(fm)==(st!='unknown'),'inconsistent observation state')
        detached={**row,'formats':sorted(fm)};ident=digest(detached);need(ident not in seen,'duplicate observation');seen.add(ident)
        clean.append(detached);grouped[st].append(fm)
    return grouped,sorted(clean,key=digest)

def _reviewed(rows, job_ref):
    need(type(rows) is list and len(rows)<=len(FORMATS),'invalid artifact list')
    result={};payloads={}
    for row in rows:
        shape(row,'chain binding');args=shape(row['binding'],'expected_tip current_profile_ref artifact preview format source design source_format renderer_ref')
        fmt=args['format'];need(type(fmt) is str and fmt in FORMATS and fmt not in result,'duplicate or invalid artifact format')
        try: binding=versions.review_binding(row['chain'],job_ref=job_ref,**args)
        except versions.VersionError:raise FormatError('artifact review mismatch') from None
        result[fmt]=binding;payloads[fmt]=args['artifact']
    return result,payloads

def select(job_ref, observations, artifacts, owner_choice=None):
    """Select only a format supported by bound posting evidence and exact reviewed bytes."""
    ref(job_ref)
    need(owner_choice is None or type(owner_choice) is str and owner_choice in FORMATS,'invalid owner choice')
    grouped,observed=_observations(observations,job_ref);reviewed,_=_reviewed(artifacts,job_ref)
    sets={k:set.intersection(*grouped[k]) if grouped[k] else set() for k in ('requested','accepted','preferred')}
    conflicts=any(grouped[k] and not sets[k] for k in sets)
    allowed=sets['requested'] or sets['accepted'] or sets['preferred']
    if grouped['requested'] and grouped['accepted']:
        allowed=sets['requested'] & sets['accepted'];conflicts=conflicts or not allowed
    if grouped['preferred'] and allowed and not (sets['preferred'] & allowed):conflicts=True
    chosen=None;state='unknown';reason='posting_format_unobserved'
    if conflicts:state='held';reason='conflicting_posting_evidence'
    elif allowed:
        if owner_choice is not None:
            if owner_choice not in allowed:state='held';reason='owner_choice_not_accepted'
            else:chosen=owner_choice
        elif len(allowed)==1:chosen=next(iter(allowed))
        elif len(sets['preferred'] & allowed)==1:chosen=next(iter(sets['preferred'] & allowed))
        else:state='held';reason='owner_format_choice_required'
        if chosen is not None:
            if chosen not in reviewed:state='held';reason='reviewed_artifact_unavailable'
            else:state='ready_for_review';reason='exact_reviewed_artifact'
    profile_refs={v['profile_ref'] for v in reviewed.values()}
    need(len(profile_refs)<=1,'artifact profiles disagree')
    payload={'schema':1,'job_ref':job_ref,'observations':observed,'requested':sorted(sets['requested']),'accepted':sorted(sets['accepted']),'preferred':sorted(sets['preferred']),'allowed':sorted(allowed),'available_reviewed':sorted(reviewed),'owner_choice':owner_choice,'chosen_format':chosen,'state':state,'reason':reason,'review_binding':reviewed.get(chosen) if state=='ready_for_review' else None,'submission_authority':False}
    return {**payload,'selection_ref':digest(payload)}

def prepare_packet(job_ref, context, resume_path=None):
    """Private draft metadata, no raw source or document bytes in the result."""
    if context is None:return select(job_ref,[],[])
    shape(context,'observations artifacts owner_choice')
    plan=select(job_ref,context['observations'],context['artifacts'],context['owner_choice'])
    if plan['state']=='ready_for_review' and plan['chosen_format'] in FILE_FORMATS:
        # Ordinary draft readback only. Protected host must recheck at actual effect.
        if not isinstance(resume_path,Path):raise FormatError('selected file unavailable')
        try:
            before=resume_path.lstat()
            need(stat.S_ISREG(before.st_mode) and not getattr(before,'st_file_attributes',0)&0x400 and 0<before.st_size<=versions.MAX_DOCUMENT,'selected file unavailable')
            fd=os.open(resume_path,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_NOFOLLOW',0))
            try:
                opened=os.fstat(fd)
                def identity(x):return x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns
                need(stat.S_ISREG(opened.st_mode) and identity(before)==identity(opened),'selected file changed')
                with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(versions.MAX_DOCUMENT+1)
                need(len(raw)==opened.st_size and identity(os.fstat(fd))==identity(opened) and identity(resume_path.lstat())==identity(opened),'selected file changed')
            finally:os.close(fd)
        except OSError:raise FormatError('selected file unavailable') from None
        need(hashlib.sha256(raw).hexdigest()==plan['review_binding']['artifact_sha256'],'selected file does not match reviewed artifact')
    return plan

def _selection(record):
    shape(record,'schema job_ref observations requested accepted preferred allowed available_reviewed owner_choice chosen_format state reason review_binding submission_authority selection_ref')
    need(type(record['schema']) is int and record['schema']==1 and type(record['state']) is str and record['state']=='ready_for_review' and record['submission_authority'] is False,'selection not ready')
    job_ref=ref(record['job_ref']); grouped,observed=_observations(record['observations'],job_ref)
    need(observed==record['observations'],'noncanonical evidence')
    sets={k:set.intersection(*grouped[k]) if grouped[k] else set() for k in ('requested','accepted','preferred')}
    need(all(_formats(record[k])==sets[k] and record[k]==sorted(sets[k]) for k in sets),'observation projection mismatch')
    need(not any(grouped[k] and not sets[k] for k in sets),'conflicting posting evidence')
    allowed=sets['requested'] or sets['accepted'] or sets['preferred']
    if grouped['requested'] and grouped['accepted']:allowed=sets['requested'] & sets['accepted']
    need(bool(allowed) and _formats(record['allowed'])==allowed and record['allowed']==sorted(allowed),'selection allowed mismatch')
    need(not grouped['preferred'] or bool(sets['preferred'] & allowed),'conflicting posting evidence')
    chosen=record['chosen_format'];need(type(chosen) is str and chosen in allowed,'invalid selected format')
    available=_formats(record['available_reviewed']);need(chosen in available and record['available_reviewed']==sorted(available),'selected artifact unavailable')
    choice=record['owner_choice'];need(choice is None or type(choice) is str and choice==chosen,'invalid owner selection')
    need(choice is not None or len(allowed)==1 or sets['preferred'] & allowed=={chosen},'unresolved format selection')
    need(type(record['reason']) is str and record['reason']=='exact_reviewed_artifact','invalid selection reason')
    b=shape(record['review_binding'],'schema version_ref job_ref profile_ref artifact_sha256 preview_sha256 format source_sha256 design_sha256 source_format renderer_ref state publication_or_submission_authority')
    for k in ('version_ref','job_ref','profile_ref','artifact_sha256','preview_sha256','source_sha256','design_sha256','renderer_ref'):ref(b[k])
    need(type(b['schema']) is int and b['schema']==1 and b['job_ref']==job_ref and type(b['format']) is str and b['format']==chosen and type(b['source_format']) is str and b['source_format'] in versions.SOURCE_FORMATS and type(b['state']) is str and b['state']=='exact_bytes_match' and b['publication_or_submission_authority'] is False,'invalid artifact review binding')
    need(ref(record['selection_ref'])==digest({k:v for k,v in record.items() if k!='selection_ref'}),'selection integrity mismatch')
    return record

def reconcile_receipt(existing, selection, receipt):
    """Bind a host supplied artifact outcome. Does not authenticate the host or grant submission."""
    sel=_selection(selection)
    shape(receipt,'selection_ref job_ref version_ref format artifact_sha256 attempt_ref receipt_ref state observed_at receipt_kind');timestamp(receipt['observed_at'])
    need(type(receipt['receipt_kind']) is str and receipt['receipt_kind']=='requisition_artifact','receipt is not requisition specific')
    for k in ('selection_ref','job_ref','version_ref','artifact_sha256','attempt_ref','receipt_ref'):ref(receipt[k])
    need(type(receipt['state']) is str and receipt['state'] in ('accepted','rejected','unknown'),'invalid receipt state')
    need(type(receipt['format']) is str and receipt['format']==sel['chosen_format'] and receipt['selection_ref']==sel['selection_ref'] and receipt['job_ref']==sel['job_ref'],'receipt target mismatch')
    binding=sel['review_binding'];need(receipt['version_ref']==binding['version_ref'] and receipt['artifact_sha256']==binding['artifact_sha256'],'receipt artifact mismatch')
    need(len({receipt['attempt_ref'],receipt['receipt_ref'],receipt['selection_ref'],receipt['version_ref'],receipt['artifact_sha256'],receipt['job_ref']})==6,'receipt reference alias')
    need(type(existing) is list and len(existing)<=256,'invalid receipt ledger')
    out=[];seen_refs=set();replay=False
    for row in existing:
        shape(row,'selection_ref job_ref version_ref format artifact_sha256 attempt_ref receipt_ref state observed_at receipt_kind submission_authority');timestamp(row['observed_at'])
        need(type(row['receipt_kind']) is str and row['receipt_kind']=='requisition_artifact','invalid prior receipt kind')
        need(row['submission_authority'] is False,'invalid prior authority')
        for k in ('selection_ref','job_ref','version_ref','artifact_sha256','attempt_ref','receipt_ref'):ref(row[k])
        need(type(row['format']) is str and row['format'] in FORMATS and type(row['state']) is str and row['state'] in ('accepted','rejected','unknown'),'invalid prior receipt')
        prior_refs={row['attempt_ref'],row['receipt_ref']};need(len(prior_refs)==2 and not prior_refs & seen_refs,'duplicate prior receipt');seen_refs.update(prior_refs)
        same=bool(prior_refs & {receipt['attempt_ref'],receipt['receipt_ref']})
        if same:need(row=={**receipt,'submission_authority':False},'receipt replay conflict');replay=True
        out.append(dict(row))
    if not replay:
        need(len(out)<256,'receipt ledger limit reached')
        out.append({**receipt,'submission_authority':False})
    return out


def _packet_job(packet):
    from .util import canonical_url
    need(type(packet) is dict and all(type(k) is str for k in packet), 'invalid private packet')
    job=packet.get('job');need(type(job) is dict and all(type(k) is str for k in job), 'invalid packet posting')
    need(type(job.get('id')) is str and type(job.get('url')) is str,'invalid packet posting')
    return job_reference(job['id'],canonical_url(job['url']))

def _packet_receipts(existing, selection):
    need(type(existing) is list and len(existing)<=256,'invalid packet receipt ledger')
    out=[]
    for row in existing:
        # Astra A3: an unknown packet effect is a terminal historical fence,
        # including when older versions already persisted a later attempt.
        need(not out or out[-1]['state']!='unknown','uncertain prior packet receipt history')
        shape(row,'selection_ref job_ref version_ref format artifact_sha256 attempt_ref receipt_ref state observed_at receipt_kind submission_authority')
        need(row['submission_authority'] is False,'invalid packet prior authority')
        # A packet is one requisition and one selected artifact. The generic
        # multi-job receipt ledger remains available through reconcile_receipt.
        raw={k:v for k,v in row.items() if k!='submission_authority'}
        # Astra A4: validated canonical UTC timestamps compare in stored order.
        need(not out or timestamp(row['observed_at'])>=out[-1]['observed_at'],'packet receipt observation chronology mismatch')
        out=reconcile_receipt(out,selection,raw)
    need(len(out)==len(existing),'duplicate packet receipt')
    return out

def reconcile_packet_receipt(packet, receipt):
    """Return the private packet receipt history; never an application success."""
    job_ref=_packet_job(packet);selection=_selection(packet.get('resume_format'))
    need(selection['job_ref']==job_ref,'packet posting mismatch')
    existing=_packet_receipts(packet.get('resume_format_receipts'),selection)
    updated=reconcile_receipt(existing,selection,receipt)
    # A replay does not append a row; an actual append must not move backward.
    if len(updated)>len(existing) and existing:
        need(updated[-1]['observed_at']>=existing[-1]['observed_at'],'packet receipt observation chronology mismatch')
    if any(row['state']=='unknown' for row in existing):
        need(updated==existing,'uncertain prior packet receipt')
    return {**packet,'resume_format_receipts':updated}

MAX_PACKET=16*1024*1024

def _packet_path(path, packet=None):
    need(isinstance(path,Path),'invalid packet path')
    if packet is not None:
        job=packet.get('job',{});ident=job.get('id')
        need(type(ident) is str and 0<len(ident)<=128 and all(c.isascii() and (c.isalnum() or c in '_-') for c in ident) and path.name==ident+'.json','invalid packet path')
    try:path.parent.mkdir(parents=True,exist_ok=True);root=path.parent.resolve(strict=True)
    except OSError:raise FormatError('packet directory unavailable') from None
    return root/path.name

@contextmanager
def _packet_lock(path):
    lock=path.with_name('.'+path.name+'.format.lock')
    try:fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_BINARY',0),0o600)
    except OSError:raise FormatError('packet custody busy or unavailable') from None
    owned=os.fstat(fd)
    try:yield
    finally:
        os.close(fd)
        try:
            now=lock.lstat()
            if (now.st_dev,now.st_ino)==(owned.st_dev,owned.st_ino):lock.unlink()
        except FileNotFoundError:pass
        except OSError:raise FormatError('packet lock cleanup uncertain') from None

def _file_identity(st):return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_nlink

def _read_packet(path):
    try:before=path.lstat()
    except FileNotFoundError:return None
    except OSError:raise FormatError('packet read unavailable') from None
    need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and not getattr(before,'st_file_attributes',0)&0x400 and 0<before.st_size<=MAX_PACKET,'packet path or size invalid')
    try:
        fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)|getattr(os,'O_NONBLOCK',0)|getattr(os,'O_BINARY',0))
        try:
            opened=os.fstat(fd);need(stat.S_ISREG(opened.st_mode) and _file_identity(opened)==_file_identity(before),'packet changed while reading')
            with os.fdopen(fd,'rb',closefd=False) as stream:raw=stream.read(MAX_PACKET+1)
            need(len(raw)==opened.st_size and _file_identity(os.fstat(fd))==_file_identity(opened) and _file_identity(path.lstat())==_file_identity(opened),'packet changed while reading')
        finally:os.close(fd)
    except OSError:raise FormatError('packet read unavailable') from None
    return raw,_file_identity(before)

def _parse_packet(raw):
    def pairs(rows):
        out={}
        for k,v in rows:
            need(k not in out,'duplicate packet field');out[k]=v
        return out
    def bad(_):raise FormatError('invalid packet number')
    try:value=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
    except (ValueError,UnicodeError,RecursionError) as exc:
        if isinstance(exc,FormatError):raise
        raise FormatError('invalid packet data') from None
    need(type(value) is dict,'invalid private packet');return value

def _publish_packet(path, prior, packet):
    try:raw=(json.dumps(packet,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
    except (ValueError,TypeError,UnicodeError,RecursionError):raise FormatError('invalid packet data') from None
    need(0<len(raw)<=MAX_PACKET,'packet size invalid')
    temp=None
    try:
        fd,temp=tempfile.mkstemp(prefix='.'+path.name+'.',suffix='.tmp',dir=path.parent)
        with os.fdopen(fd,'wb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        need(_read_packet(path)==prior,'packet changed before replace')
        os.replace(temp,path);temp=None
        after=_read_packet(path);need(after is not None and after[0]==raw,'packet write readback mismatch')
        # Directory fsync is not universally available on Windows. The tested
        # guarantee is cooperative serialization and atomic file replacement.
        if os.name!='nt':
            dfd=os.open(path.parent,os.O_RDONLY|getattr(os,'O_DIRECTORY',0))
            try:os.fsync(dfd)
            finally:os.close(dfd)
    except OSError:raise FormatError('packet write or durability uncertain') from None
    finally:
        if temp is not None:
            try:os.unlink(temp)
            except FileNotFoundError:pass
    return packet

def _pending_packet(packet, job_ref):
    need(_packet_job(packet)==job_ref,'packet posting mismatch')
    need(type(packet.get('schema_version')) is int and packet['schema_version']==2 and packet.get('review_required') is True and type(packet.get('approval')) is str and packet['approval']=='pending' and packet.get('external_submission_performed') is False and type(packet.get('prepared_at')) is str and bool(packet['prepared_at']),'packet state requires review')
    has_format='resume_format' in packet;has_receipts='resume_format_receipts' in packet
    need(has_format==has_receipts,'incomplete packet format state')
    if not has_format:return [] # Legacy pending draft, no format history.
    record=shape(packet['resume_format'],'schema job_ref observations requested accepted preferred allowed available_reviewed owner_choice chosen_format state reason review_binding submission_authority selection_ref')
    need(ref(record['job_ref'])==job_ref and record['submission_authority'] is False and type(record['state']) is str and record['state'] in ('unknown','held','ready_for_review'),'invalid packet format state')
    receipts=packet['resume_format_receipts'];need(type(receipts) is list,'invalid packet receipt ledger')
    if record['state']=='ready_for_review':return _packet_receipts(receipts,_selection(record))
    need(not receipts and record['review_binding'] is None,'packet format receipt mismatch')
    need(type(record['schema']) is int and record['schema']==1 and type(record['reason']) is str,'invalid packet format state')
    grouped,observed=_observations(record['observations'],job_ref)
    need(record['observations']==observed,'invalid packet observations')
    sets={k:set.intersection(*grouped[k]) if grouped[k] else set() for k in ('requested','accepted','preferred')}
    conflicts=any(grouped[k] and not sets[k] for k in sets)
    allowed=sets['requested'] or sets['accepted'] or sets['preferred']
    if grouped['requested'] and grouped['accepted']:
        allowed=sets['requested'] & sets['accepted'];conflicts=conflicts or not allowed
    if grouped['preferred'] and allowed and not (sets['preferred'] & allowed):conflicts=True
    for key,expected in {**sets,'allowed':allowed}.items():
        need(_formats(record[key])==expected and record[key]==sorted(expected),'invalid packet format projection')
    available=_formats(record['available_reviewed']);need(record['available_reviewed']==sorted(available),'invalid packet artifact projection')
    for key in ('owner_choice','chosen_format'):
        value=record[key];need(value is None or type(value) is str and value in FORMATS,'invalid packet format choice')
    stored_ref=record['selection_ref']
    if stored_ref is None:
        baseline=select(job_ref,[],[]);expected={**baseline,'state':'held','reason':'format_context_invalid','selection_ref':None}
        need(record==expected,'invalid held packet format')
    else:
        chosen=None;state='unknown';reason='posting_format_unobserved';choice=record['owner_choice']
        if conflicts:state='held';reason='conflicting_posting_evidence'
        elif allowed:
            if choice is not None:
                if choice not in allowed:state='held';reason='owner_choice_not_accepted'
                else:chosen=choice
            elif len(allowed)==1:chosen=next(iter(allowed))
            elif len(sets['preferred'] & allowed)==1:chosen=next(iter(sets['preferred'] & allowed))
            else:state='held';reason='owner_format_choice_required'
            if chosen is not None:
                need(chosen not in available,'nonready packet has reviewed selected artifact')
                state='held';reason='reviewed_artifact_unavailable'
        need((record['state'],record['reason'],record['chosen_format'])==(state,reason,chosen),'packet format state mismatch')
        need(ref(stored_ref)==digest({k:v for k,v in record.items() if k!='selection_ref'}),'packet format integrity mismatch')
    return []

def write_prepared_packet(path, packet):
    """Cooperative private packet transaction; never overwrite receipt custody."""
    job_ref=_packet_job(packet);need(not _pending_packet(packet,job_ref),'new draft already has receipt history')
    path=_packet_path(path,packet)
    with _packet_lock(path):
        prior=_read_packet(path)
        if prior is not None:
            old=_parse_packet(prior[0]);rows=_pending_packet(old,job_ref)
            if rows:
                need(not any(row['state']=='unknown' for row in rows),'uncertain prior packet receipt')
                need(old['resume_format']==packet['resume_format'],'existing receipt selection changed')
                left={k:v for k,v in old.items() if k not in ('prepared_at','resume_format_receipts')}
                right={k:v for k,v in packet.items() if k not in ('prepared_at','resume_format_receipts')}
                need(left==right,'existing receipt packet changed')
                return old # Exact replay leaves original bytes and history intact.
        return _publish_packet(path,prior,packet)

def reconcile_packet_receipt_file(path, receipt, *, expected_packet_sha256):
    """Persist an already obtained host receipt with a current exact packet witness."""
    ref(expected_packet_sha256);path=_packet_path(path)
    with _packet_lock(path):
        prior=_read_packet(path);need(prior is not None and hashlib.sha256(prior[0]).hexdigest()==expected_packet_sha256,'stale packet witness')
        old=_parse_packet(prior[0]);_packet_path(path,old);_pending_packet(old,_packet_job(old))
        updated=reconcile_packet_receipt(old,receipt)
        if updated==old:return old
        return _publish_packet(path,prior,updated)
