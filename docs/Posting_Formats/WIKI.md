# Posting format evidence wiki

| Topic | Reference |
| --- | --- |
| Format observation | `job_pipeline/posting_formats.py` |
| Exact artifact version | `job_pipeline/resume_versions.py` |
| Private draft record | `job_pipeline/agents.py` |
| Outcome custody | `reconcile_packet_receipt` |
| Requisition default risk | [Greenhouse candidate FAQ](https://support.greenhouse.io/hc/en-us/articles/43418495049499-MyGreenhouse-FAQ-for-Candidates) |
| Shared design case evidence | [Public pinned catalog](https://github.com/PurpleIndustriesAI/Resume_Lab/blob/38ce1b4ca7a18d70903a6ef78bd816589f5c2267/examples/Successful_Resumes/Catalog.json) |

Distinguish observed requirement, supported renderer, exact reviewed artifact, actual destination receipt and separately authorized application effect. No stage implies the next. Private records remain private.

A2: `write_prepared_packet` and `reconcile_packet_receipt_file` share cooperative packet custody. A receipt from another requisition is invalid in a packet even when both receipts belong in a separate multi job ledger. Exact repeat preserves the original receipt history and packet bytes. The protected host remains responsible for actual receipt authenticity and native effect custody.

A3 historical receipt custody: an unknown row closes the packet sequence; older mixed histories hold without rewriting. See the [source guide](README.md) and [Qwen steps](QWEN_4_35B.md).

A4: stored and newly appended packet receipts must have nondecreasing canonical UTC observation timestamps. Equal times and eligible exact read only replay are supported. Generic multi requisition history is unaffected.
