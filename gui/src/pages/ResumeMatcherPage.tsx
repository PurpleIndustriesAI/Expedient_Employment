/** Implementation: Astra 6.2. Keep the existing page while withholding the external uploader. */
export default function ResumeMatcherPage() {
  return (
    <section className="space-y-3 rounded-lg border border-slate-800 bg-slate-950 p-6" aria-labelledby="resume-evidence-title">
      <h1 id="resume-evidence-title" className="text-lg font-semibold text-slate-100">Résumé evidence</h1>
      <p className="text-sm text-slate-200">
        External ATS preview is unavailable. This app will not upload your résumé to a separate service.
      </p>
      <p className="text-sm text-slate-400">
        Job matching and tailoring still use your reviewed profile. Review the private draft before applying.
      </p>
    </section>
  );
}
