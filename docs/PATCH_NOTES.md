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

### Owner selected recruitment

* The desktop **Résumé evidence** view now runs fit and documented skill coverage against a selected stored role without sending a résumé anywhere. It reports an unknown ratio if structured skill requirements are absent. It is not an employer ATS grade.
* **Prepare Draft** asks for a local DOCX in the native picker and confirms the selected role and filename. It reuses the existing Agent C packet writer and current Agent B handoff. Role or file changes require a fresh confirmation. Repeating the same still valid selection reconciles a local packet if the first response was interrupted; it does not repeat an outside action.
* The packaged profile remains a blank template, outside the path used by existing private profiles. The candidate source has a blank default and synthetic fixtures. Packaging now refuses an unpinned Electron Builder. No binary was built, signed, or tested on a native desktop.

### What changed

* Job listings no longer let model replies replace the captured role identity, requirements, or fit score. The app retains visible employer application rules, including a stated no AI policy. Known hidden markup is filtered; detection is not the trust boundary.
* Matching and private drafts use the owner reviewed profile. Imported document text may be inspected locally but cannot certify new skills or credentials. Inline hidden, deleted and field instruction text are omitted from the bounded Word preview. The original résumé and its layout stay unchanged.
* The assistant can summarize evidence without tools. Use a fresh conversation for a separate explicit action after a tool result or image has entered the current conversation. The application browser dry run remains a plan only.
* The external ATS preview, raw résumé upload, sidecar launch, model grade blend and model controlled application browser execution are unavailable through this app. Normal job discovery, deterministic fit, private packet drafting and manual review remain. PDF and OCR are not accepted as automated résumé evidence.

### Verification

* Eight boundary regressions and five owner workflow regressions passed against the source: ingress, Word extraction, unsupported document modes, match scoring, private packets, ATS transport, application dry run and assistant tool restrictions.
* Python on Linux: 187 passed, 1 skipped and the same 6 environment failures as the baseline. Four were Windows browser token path fixtures, one required DNS, and one required Windows PowerShell.
* Electron boundary tests on Linux: 22 passed of 23 on the candidate, including three new native boundary simulations. The baseline passed 19 of 20. The remaining test expects Windows child path formatting. Main script syntax passed. No native installer, desktop UI render, employer request, real ATS provider or cross platform release was tested.

### Before deploying

Recheck public release source, exercise the supported native packages on each target platform, and use only synthetic accounts and fixtures until the security gates pass. Refresh older stored rankings from an authorized public capture. Do not restart an installed ATS sidecar or resubmit any application to test this patch.
