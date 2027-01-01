# Posting format selection and receipt custody

Job EXPEDIENT POSTING FORMAT A1. Author Astra source worker, exact served model unavailable. Source review candidate.

## Human workflow

1. Read the actual employer posting or current application form. Record explicit requested, accepted or preferred formats and the evidence reference. Unknown is a state, not a format. General provider advice is not a particular requisition requirement.
2. The supported metadata identifiers are `pdf`, `doc`, `docx`, `html`, `link` and `form`. HTML uploaded as a file is distinct from a portfolio URL. The document payload entered into a form is distinct from a file upload. Legacy `markdown` and `json` remain valid lineage inputs but are not inferred employer submission formats. A wildcard or unknown format token requires review.
3. Prepare the exact version and preview through an existing verified renderer or owner approved route. The lineage records the actual supplied bytes. Format labels do not establish that the document was rendered or the portal accepted it. This component does not implement a DOC exporter, HTML uploader, link publisher or form sender.
4. Supply the exact posting observation, the reviewed artifacts and an explicit owner choice when multiple supported options remain. The requested format controls; an accepted alternate to a preference requires owner selection. No arbitrary fallback, no selection based solely on file extension or availability. Conflicting evidence and unavailable selected artifacts stay held.
5. The real Agent C draft writes `resume_format` and an initially empty `resume_format_receipts` into the existing private application packet. For a file, it checks the current bounded regular file bytes against the exact reviewed artifact. For link or form, only the exact reviewed payload can establish draft readiness. The old manual draft path remains available with unknown format and mandatory review; unknown does not authorize submission.
6. When the protected host obtains a genuine requisition specific result, call `reconcile_packet_receipt` with the current private packet and the exact receipt. The receipt must bind the job, selection, format, version, artifact, attempt and independent receipt identity. Persist only through the existing authorized private record path. An account default or generic upload readback is insufficient. Identical receipt replay is idempotent; conflicting or uncertain effects stay held. Never replay an application to resolve a missing result.

## Greenhouse format and version caveat

The [official candidate FAQ](https://support.greenhouse.io/hc/en-us/articles/43418495049499-MyGreenhouse-FAQ-for-Candidates), reviewed January 1, 2027 UTC, recommends PDF generally. The candidate portal retains only the latest resume as its default and the earlier application file may no longer be visible. It states that completed applications cannot be edited through the portal and repeating the application does not replace the first. Therefore the current account default is neither the actual file sent to a prior job nor a reliable historical receipt. Same account, two requisitions must use distinct job and version custody through independent actual acceptance.

## Shared resume design evidence

Use the [public Successful Resume catalog](https://github.com/PurpleIndustriesAI/Resume_Lab/blob/38ce1b4ca7a18d70903a6ef78bd816589f5c2267/examples/Successful_Resumes/Catalog.json) by pinned revision and stable case ID. Its creator reported outcomes are research context, not evidence of this applicant's credentials, required format or hiring likelihood. Do not copy applicant documents or private data. The [archive guide](https://github.com/PurpleIndustriesAI/Resume_Lab/blob/38ce1b4ca7a18d70903a6ef78bd816589f5c2267/examples/Successful_Resumes/README.md) explains scope.

## Source acceptance and remaining native work

```
python -B -m unittest discover -s tests -p test_posting_formats.py -v
python -B -m unittest discover -s tests -p test_resume_versions.py -v
```

The source verifies metadata consistency and exact supplied bytes, not source authenticity, owner authority, native renderer execution, browser form selection, actual portal acceptance or submission. The normal protected host must obtain current posting and field evidence, verify the actual renderer and destination, recheck the version at the effect boundary, and write the actual receipt transaction. A result from `reconcile_packet_receipt` never changes application approval or submission state. Existing root manifest regeneration belongs to the consolidated review rather than an overlapping independent source lane.

See [catalog](CATALOG.json), [wiki](WIKI.md), [mind map](MIND_MAP.md) and [Qwen instructions](QWEN_4_35B.md).

## A2 packet receipt preservation

An existing receipt belongs to the exact private packet, not merely its job filename. Repeating preparation with the same selection and same packet after receipt reconciliation returns the original bytes and history without rewriting. Changed selection, changed candidate data, foreign requisition history, incomplete prior state, prior approval or uncertain effects require explicit review. A draft without a receipt may be updated only while its existing state remains eligible. Existing legacy pending drafts can gain the new format record without erasing a receipt.

Use `reconcile_packet_receipt_file` with the current packet SHA256 and the independently obtained requisition receipt. It serializes cooperative writers using one exclusive lock, writes a unique sibling temporary file, flushes and replaces the exact current packet, then checks the actual bytes. A stale packet witness, an occupied lock, malformed data, alias or uncertain write is held without replay. Never delete a lock automatically after a crash; first verify that its owner is inactive and reconcile the actual file and receipt through the existing protected host. No native Windows protected handle transaction is established by source tests; competing writers must use the same custody path. The generic multi job receipt ledger remains separate from the requisition specific packet history.

## A3 historical packet custody

Independent source review reproduced an older packet containing an unknown receipt followed by a separate accepted attempt. A2 accepted replay of that later receipt with an exact packet digest. A3 validates stored chronology before projection or writing; any row after an unknown outcome holds the packet history unchanged. An accepted receipt followed by a final unknown receipt retains its exact read only replay. Generic receipt reconciliation is unchanged for multiple requisitions. Historical repair and protected host reconciliation remain separate from this source correction.

Model attribution: Astra source worker, exact served model unavailable. Fictional source tests only; no native submission or provider authentication.

## A4 observation chronology

A packet receipt history must contain canonical UTC observation times in nondecreasing stored order. The same rule applies to a newly appended receipt. Equal timestamps are valid; an unchanged exact replay does not append a row. A backdated new receipt or reordered older packet holds the original bytes for independent reconciliation. The unknown outcome fence remains in effect. Generic multi requisition reconciliation is unchanged.
