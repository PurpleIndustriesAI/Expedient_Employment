/** Implementation: Astra 6.2. Private role evidence and owner requested drafts. */
import { useEffect, useState } from 'react';
import { api, isDesktop } from '@/lib/api';
import type { RecruitmentCoverage, RecruitmentRole } from '@/lib/api';

function Skills({ label, terms }: { label: string; terms: string[] }) {
  return (
    <div>
      <h2 className="font-medium text-slate-100">{label}</h2>
      {terms.length ? (
        <ul className="list-inside list-disc break-words text-sm text-slate-300">
          {terms.map((term, index) => <li key={index}>{term}</li>)}
        </ul>
      ) : <p className="text-sm text-slate-400">None identified.</p>}
    </div>
  );
}

export default function ResumeMatcherPage() {
  const [roles, setRoles] = useState<RecruitmentRole[]>([]);
  const [selected, setSelected] = useState('');
  const [coverage, setCoverage] = useState<RecruitmentCoverage | null>(null);
  const [loading, setLoading] = useState(true);
  const [preparing, setPreparing] = useState(false);
  const [coverageLoading, setCoverageLoading] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let current = true;
    void api.recruitmentRoles().then((value) => {
      if (current) setRoles(value);
    }).catch(() => {
      if (current) setError('Stored roles could not be loaded. Reopen this view to retry.');
    }).finally(() => {
      if (current) setLoading(false);
    });
    return () => { current = false; };
  }, []);

  useEffect(() => {
    if (!selected) return;
    let current = true;
    void api.recruitmentCoverage(selected).then((value) => {
      if (current) setCoverage(value);
    }).catch(() => {
      if (current) setError('Coverage could not be calculated for this role. Refresh the stored role and try again.');
    }).finally(() => {
      if (current) setCoverageLoading(false);
    });
    return () => { current = false; };
  }, [selected]);

  async function prepare() {
    if (!selected || coverage?.id !== selected || preparing) return;
    setPreparing(true);
    setNotice('');
    setError('');
    try {
      const result = await api.recruitmentPrepare(selected, coverage.role_fingerprint);
      if (result.status === 'awaiting_review') setNotice('Private draft ready for your review. Nothing was submitted.');
      if (result.status === 'needs_information') setNotice(
        'Private draft saved. Review ' + result.unresolved_count + ' missing fields. Nothing was submitted.',
      );
      if (result.status === 'busy') setNotice('Another draft is being prepared. Wait and check its result.');
      if (result.status === 'cancelled') setNotice('No draft was changed.');
    } catch {
      setError('Draft completion was not verified. Check for a current Agent B review and consented application profile, then retry the same selection to reconcile.');
    } finally {
      setPreparing(false);
    }
  }

  return (
    <section className="space-y-5 rounded-lg border border-slate-800 bg-slate-950 p-6" aria-labelledby="resume-evidence-title">
      <h1 id="resume-evidence-title" className="text-lg font-semibold text-slate-100">Résumé evidence</h1>
      <p className="text-sm text-slate-300">
        Coverage uses your reviewed profile and the stored job. It is not an employer ATS grade.
        No résumé is needed for coverage. External ATS uploads and model driven form filling or submission remain unavailable.
      </p>
      {!isDesktop && <p className="text-sm text-slate-400">Open the desktop app to work with stored roles.</p>}
      {loading && <p role="status">Loading stored roles.</p>}
      {isDesktop && !loading && !roles.length && !error && <p>No stored roles. Find or import a posting first.</p>}
      {!!roles.length && (
        <div className="flex flex-wrap items-center gap-3">
          <label htmlFor="recruitment-role">Stored role</label>
          <select id="recruitment-role" disabled={preparing} value={selected} className="max-w-full rounded border border-slate-700 bg-slate-900 p-2" onChange={(event) => {
            setSelected(event.target.value);
            setCoverage(null);
            setCoverageLoading(Boolean(event.target.value));
            setNotice('');
            setError('');
          }}>
            <option value="">Choose a role</option>
            {roles.map((role) => <option key={role.id} value={role.id}>{role.title} · {role.company}</option>)}
          </select>
          <button type="button" onClick={() => void prepare()} disabled={!coverage || coverage.id !== selected || preparing}
            className="rounded bg-cyan-400 px-3 py-2 font-medium text-slate-950 disabled:opacity-40">
            {preparing ? 'Preparing draft' : 'Prepare Draft'}
          </button>
        </div>
      )}
      {coverageLoading && <p role="status">Checking documented skills.</p>}
      {coverage && !coverage.available && <p>Coverage is unavailable until you save a reviewed candidate profile.</p>}
      {coverage?.available && (
        <div className="grid gap-4 rounded-lg border border-slate-800 p-4 sm:grid-cols-2">
          <p className="sm:col-span-2">
            Internal fit {coverage.fit_score} / 100. Skills component {coverage.skills_score} / 100.
            {coverage.stated_total === null
              ? ' No structured skill requirements are available for a coverage ratio.'
              : ' Documented coverage: ' + coverage.stated_matched.length + ' of ' + coverage.stated_total + ' stated skills.'}
          </p>
          <Skills label="Documented matches in this posting" terms={coverage.matched_skills} />
          {coverage.stated_total !== null && <Skills label="Stated skills not documented" terms={coverage.stated_missing} />}
        </div>
      )}
      {notice && <p role="status" className="text-sm text-slate-200">{notice}</p>}
      {error && <p role="alert" className="text-sm text-rose-300">{error}</p>}
    </section>
  );
}
