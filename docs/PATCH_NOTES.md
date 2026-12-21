---
title: Expedient Employment patch notes
category: Release review
tags: [recruitment, ats, resume, security, evidence, review]
implementation_model: Astra 6.2
status: Source review
---

# Patch notes

[Recruitment security index](Recruitment_Evidence.html) · [Qwen 4 35B review guide](Recruitment_Evidence_Wiki.md) · [Application reference](APP_REFERENCE.md)

## Recruitment evidence security

**Status:** Source review. No installer, release, or deployment is part of this change.

### What changed

* Job listings no longer let model replies replace the captured role identity, requirements, or fit score. The app retains visible employer application rules, including a stated no AI policy. Known hidden markup is filtered; detection is not the trust boundary.
* Matching and private drafts use the owner reviewed profile. Imported document text may be inspected locally but cannot certify new skills or credentials. Inline hidden, deleted and field instruction text are omitted from the bounded Word preview. The original résumé and its layout stay unchanged.
* The assistant can summarize evidence without tools. Use a fresh conversation for a separate explicit action after a tool result or image has entered the current conversation. The application browser dry run remains a plan only.
* The external ATS preview, raw résumé upload, sidecar launch, model grade blend and model controlled application browser execution are unavailable through this app. Normal job discovery, deterministic fit, private packet drafting and manual review remain. PDF and OCR are not accepted as automated résumé evidence.

### Verification

* Eight synthetic regressions passed against the source: ingress, Word extraction, unsupported document modes, match scoring, private packets, ATS transport, application dry run and assistant tool restrictions.
* Python on Linux: 180 passed, 1 skipped and the same 6 environment failures as the baseline. Four were Windows browser token path fixtures, one required DNS, and one required Windows PowerShell.
* Electron boundary tests on Linux: 19 passed of 20 on both baseline and candidate. The remaining test expects Windows child path formatting. Main script syntax passed. No native installer, desktop UI render, employer request, real ATS provider or cross platform release was tested.

### Before deploying

Recheck public release source, exercise the supported native packages on each target platform, and use only synthetic accounts and fixtures until the security gates pass. Refresh older stored rankings from an authorized public capture. Do not restart an installed ATS sidecar or resubmit any application to test this patch.
