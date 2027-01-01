# Resume version receipts

Job: EXPEDIENT RESUME VERSIONING A3. Author: OpenAI assistant, exact served model unavailable. Source checkpoint only.

## What it adds

Bind a resume and the preview actually reviewed to one job and a confirmed profile snapshot using opaque references. Keep structured JSON or YAML source and design inputs separate, with exact source and design digests and the host supplied renderer identity. Each new version points to its previous version. Restoring an earlier document creates a new record without altering the previous history. A private portable JSON manifest contains only references, exact document digests and revision lineage.

Existing resume text extraction, evidence based tailoring, application records, candidate intake, Resume Matcher and Resume Lab remain their own components. No new external service, profile database, credentials, or application process is introduced.

## Human use

1. Select the job and the verified profile snapshot in the existing workspace.
2. Render a separate employer specific resume without altering the master.
3. Review the exact preview and document. The workspace should bind the document bytes, preview bytes, target, profile reference, structured source, design and renderer reference.
4. Keep the manifest and retained documents in an owner controlled protected local document store. Do not put them in Git, send them to a model, or expose the fingerprints publicly.
5. If a new draft or profile correction arrives, review the current version again. A restored version likewise requires review and creates a new history entry.

The source component does not implement storage, rendering, profile attestation, an actual sidebar, a human approval mechanism or an application sender. A host integration must bind its own protected document store and exact current head transaction. If an existing approved resume record is consumed, the host must verify the document and preview bytes match that approval. The matching receipt alone never grants permission to submit.

## Source acceptance

```
python -B -m unittest discover -s tests -p test_resume_versions.py -v
```

Expected 31 ordinary fictional controls, including stale review, altered bytes, wrong job, changed profile, restored content, source and design changes, renderer identity, malformed manifest and bounded history. No new dependency. All source functions accept supplied bytes or metadata only. The 16 MiB document and preview bound, 1 MiB manifest bound and 256 version limit hold rather than silently pruning history. The host may use a separate protected archival workflow after owner review; this module does not delete anything. The manifest is neither encrypted storage nor authenticated approval, and does not contain the document needed to restore content.

## Design research

Reactive Resume upstream snapshot d7c902319476e79859281678d5dfef2f4325ede7, MIT license, copyright Amruth Pillai. Concepts reviewed include private default, import and export, distinct named document versions, restored versions, saved application linkage and independently reviewed proposals. This original Python module reuses ideas only. No upstream source, templates, branding or assets are copied.

1. [Upstream repository and license](https://github.com/reactive-resume/reactive-resume/tree/d7c902319476e79859281678d5dfef2f4325ede7)
2. [Import guidance](https://github.com/reactive-resume/reactive-resume/blob/d7c902319476e79859281678d5dfef2f4325ede7/docs/guides/importing-resumes.mdx)
3. [Export guidance](https://github.com/reactive-resume/reactive-resume/blob/d7c902319476e79859281678d5dfef2f4325ede7/docs/guides/exporting-your-resume.mdx)
4. [Version source reference](https://github.com/reactive-resume/reactive-resume/blob/d7c902319476e79859281678d5dfef2f4325ede7/packages/api/src/features/documents/version-history.ts)
5. [Privacy guidance](https://github.com/reactive-resume/reactive-resume/blob/d7c902319476e79859281678d5dfef2f4325ede7/docs/use-cases/privacy-focused-resume-builder.mdx)

RenderCV upstream snapshot d7414127c931a3b6095017bcf95e44d0e61798bd, MIT license, copyright Sina Atalay and individual contributors. Its validated source configuration separates content, design, locale and settings from its compiler pipeline. Apply the conceptual separation, not its implementation or its rendering formats. A renderer identity should be a host supplied digest of the exact executable, template assets, compiler, schema, settings and dependency manifest that produced the document. This source component does not authenticate that identity, parse YAML, execute templates, fetch images or reproduce rendering. Record inputs and outputs separately; an unchanged PDF does not make a changed source or renderer eligible for prior review.

1. [RenderCV license](https://github.com/rendercv/rendercv/blob/d7414127c931a3b6095017bcf95e44d0e61798bd/LICENSE)
2. [Architecture](https://github.com/rendercv/rendercv/blob/d7414127c931a3b6095017bcf95e44d0e61798bd/docs/developer_guide/understanding_rendercv.md)
3. [Source schema](https://github.com/rendercv/rendercv/blob/d7414127c931a3b6095017bcf95e44d0e61798bd/src/rendercv/schema/models/rendercv_model.py)
4. [CLI documentation](https://github.com/rendercv/rendercv/blob/d7414127c931a3b6095017bcf95e44d0e61798bd/docs/user_guide/cli_reference.md)

## Qwen 4 35B

Read the current protected document manifest and one job/profile snapshot reference from the host. Do not infer candidate facts. Use the existing rendering route and obtain the actual artifact, preview, structured source, design bytes and verified renderer manifest identity in the host, not in the prompt. Call `append_version` with the exact current head, and `review_binding` with the current job, profile, all four byte inputs and renderer identity. If any value changed, stop and request the ordinary review of that version. A restore uses the exact older bytes and source version reference, retains existing history and receives fresh review. Verify that the existing application authority flow separately permits any later submission. Never print or upload private manifest data.

See [catalog](CATALOG.json), [wiki](WIKI.md) and [mind map](MIND_MAP.md). Rollback removes only these additive source paths after checking no subsequent work depends on them. No native deployment or real application was tested.

A2 independently reproduced a missing explicit job reference at the review boundary. The corrected function requires the exact canonical target reference and holds null, malformed or different job references. The existing generic chain validation may omit a filter for inspection; exact review may not. No authority is created. A2 correction by OpenAI assistant, exact served model unavailable.

A3 rejects nonstring keys and string subclasses in direct Python mappings before any schema hashing, equality or serialization. Malformed nested field values remain typed failures. Exact prior target review still requires a canonical job reference. A3 correction by OpenAI assistant, exact served model unavailable.
