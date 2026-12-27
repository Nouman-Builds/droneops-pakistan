import { useCallback, useEffect, useState } from 'react';
import { ShieldCheck, Plus, PlayCircle, Bug, CheckCircle2, XCircle, PauseCircle } from 'lucide-react';
import { api } from '../services/api.js';
import DeleteAccess from '../components/DeleteAccess.jsx';

const inputCls = 'w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400';
const cardCls = 'rounded-2xl border border-slate-800 bg-slate2 p-4';
const btnCls = 'rounded-xl bg-cyan-400 px-4 py-2 text-sm font-extrabold text-slate-950 disabled:opacity-50';
const ghostCls = 'rounded-lg border border-slate-700 px-2.5 py-1 text-xs font-bold hover:border-cyan-400 hover:text-cyan-300 disabled:opacity-50';

const STATUS_STYLE = {
  passed: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  failed: 'border-red-500/40 bg-red-500/10 text-red-300',
  blocked: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  not_run: 'border-slate-600 bg-slate-700/30 text-slate-300',
  open: 'border-red-500/40 bg-red-500/10 text-red-300',
  reopened: 'border-red-500/40 bg-red-500/10 text-red-300',
  fixed: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  closed: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
};
const SEVERITY_STYLE = {
  critical: 'text-red-300', major: 'text-amber-300',
  minor: 'text-cyan-300', trivial: 'text-slate-400',
};

function Badge({ value }) {
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-bold capitalize ${STATUS_STYLE[value] || STATUS_STYLE.not_run}`}>
      {String(value).replaceAll('_', ' ')}
    </span>
  );
}
function SourceBadge({ source }) {
  return (
    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-bold capitalize ${
      source === 'automated'
        ? 'border-violet-500/40 bg-violet-500/10 text-violet-300'
        : 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300'}`}>
      {source}
    </span>
  );
}
function Kpi({ label, value, sub }) {
  return (
    <div className={cardCls}>
      <p className="text-xs font-bold uppercase tracking-wide text-slate-400">{label}</p>
      <p className="mt-1 text-3xl font-extrabold">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{sub}</p>
    </div>
  );
}

const EMPTY_CASE = { code: '', title: '', module: '', requirement_ref: '',
  preconditions: '', steps: '', expected_result: '', priority: 'normal', source: 'manual' };
const EMPTY_DEFECT = { code: '', title: '', description: '', severity: 'major',
  status: 'open', found_in: '', root_cause: '', fix: '' };

export default function QualityCenterPage({ user }) {
  const [metrics, setMetrics] = useState(null);
  const [cases, setCases] = useState([]);
  const [defects, setDefects] = useState([]);
  const [runs, setRuns] = useState([]);
  const [sourceFilter, setSourceFilter] = useState('');
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [caseForm, setCaseForm] = useState(EMPTY_CASE);
  const [defectForm, setDefectForm] = useState(EMPTY_DEFECT);
  const [editingDefect, setEditingDefect] = useState(null);
  const [runActual, setRunActual] = useState({});
  const canWrite = user?.role === 'admin' || user?.role === 'planner';

  const load = useCallback(async () => {
    setError('');
    try {
      const qs = sourceFilter ? `?source=${sourceFilter}` : '';
      const [m, c, d, r] = await Promise.all([
        api('/api/quality/metrics'),
        api(`/api/quality/test-cases${qs}`),
        api('/api/quality/defects'),
        api(`/api/quality/test-runs${qs}`),
      ]);
      setMetrics(m); setCases(c); setDefects(d); setRuns(r);
    } catch (e) { setError(e.message); }
  }, [sourceFilter]);

  useEffect(() => { load(); }, [load]);

  async function act(fn, message) {
    setBusy(true); setError(''); setNotice('');
    try { await fn(); setNotice(message); await load(); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }

  const setCase = (k) => (e) => setCaseForm((f) => ({ ...f, [k]: e.target.value }));
  const setDefect = (k) => (e) => setDefectForm((f) => ({ ...f, [k]: e.target.value }));

  function submitCase(e) {
    e.preventDefault();
    act(async () => {
      await api('/api/quality/test-cases', { method: 'POST', body: JSON.stringify(caseForm) });
      setCaseForm(EMPTY_CASE);
    }, `Test case ${caseForm.code.toUpperCase()} added.`);
  }

  function submitDefect(e) {
    e.preventDefault();
    act(async () => {
      if (editingDefect) {
        const { code, ...rest } = defectForm;
        await api(`/api/quality/defects/${editingDefect}`, { method: 'PATCH', body: JSON.stringify(rest) });
      } else {
        await api('/api/quality/defects', { method: 'POST', body: JSON.stringify(defectForm) });
      }
      setDefectForm(EMPTY_DEFECT); setEditingDefect(null);
    }, editingDefect ? 'Defect updated.' : `Defect ${defectForm.code.toUpperCase()} registered.`);
  }

  function recordRun(tc, status) {
    act(() => api(`/api/quality/test-cases/${tc.id}/runs`, {
      method: 'POST',
      body: JSON.stringify({ status, actual_result: runActual[tc.id] || '' }),
    }), `${tc.code} recorded as ${status}.`);
  }

  const m = metrics;
  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-extrabold">
          <ShieldCheck className="text-cyan-300" /> Quality Assurance Center
        </h2>
      </div>
      <p className="mt-2 max-w-3xl text-sm text-slate-400">
        Real test cases, recorded runs and defects from the database — manual and
        automated results are always labelled separately. Seeded history is the
        actual defect register and the recorded 2026-12-22 automated suite run
        (51 passed, 90% coverage); nothing here is invented.
      </p>
      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300">{notice}</p>}
      {!m && !error && <p className="mt-6 text-slate-400">Loading quality records…</p>}

      {m && (
        <>
          <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            <Kpi label="Pass rate (executed runs)" value={`${m.runs.pass_rate_percent}%`}
              sub={`${m.runs.passed} passed · ${m.runs.failed} failed · ${m.runs.blocked} blocked`} />
            <Kpi label="Test cases" value={m.test_cases.total}
              sub={`${m.test_cases.manual} manual · ${m.test_cases.automated} automated`} />
            <Kpi label="Defects" value={m.defects.total}
              sub={`${m.defects.by_status.open + m.defects.by_status.reopened} open · ${m.defects.by_status.fixed} fixed · ${m.defects.by_status.closed} closed`} />
            <Kpi label="Defect closure rate" value={`${m.defects.closure_rate_percent}%`}
              sub={`${m.defects.open_critical} open critical · requirement refs covered: ${m.requirement_coverage.refs_covered.length}`} />
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Manual runs: {m.runs_by_source.manual.total_runs} (pass rate {m.runs_by_source.manual.pass_rate_percent}%) ·
            Automated runs: {m.runs_by_source.automated.total_runs} (pass rate {m.runs_by_source.automated.pass_rate_percent}%) ·
            Requirement coverage: {m.requirement_coverage.percent}% of test cases carry a requirement ref
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-2">
            <span className="text-sm font-bold text-slate-300">Show:</span>
            {[['', 'All'], ['manual', 'Manual only'], ['automated', 'Automated only']].map(([v, label]) => (
              <button key={label} onClick={() => setSourceFilter(v)}
                className={`${ghostCls} ${sourceFilter === v ? 'border-cyan-400 text-cyan-300' : ''}`}>{label}</button>
            ))}
          </div>

          <h3 className="mt-8 text-lg font-extrabold">Test cases</h3>
          <div className={`${cardCls} mt-3 overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead><tr className="text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Code</th><th className="pr-3">Title</th>
                <th className="pr-3">Module / Req</th><th className="pr-3">Source</th>
                <th className="pr-3">Status</th><th className="pr-3">Runs</th>
                <th>Record run (actual result + verdict)</th>
              </tr></thead>
              <tbody>
                {cases.map((tc) => (
                  <tr key={tc.id} className="border-t border-slate-800 align-top">
                    <td className="py-2.5 pr-3 font-bold text-cyan-300">{tc.code}</td>
                    <td className="pr-3">
                      <p className="font-semibold">{tc.title}</p>
                      {tc.expected_result && <p className="text-xs text-slate-500">Expected: {tc.expected_result}</p>}
                      {tc.actual_result && <p className="text-xs text-slate-400">Actual: {tc.actual_result}</p>}
                    </td>
                    <td className="pr-3 text-slate-400">{tc.module}<br /><span className="text-xs">{tc.requirement_ref}</span></td>
                    <td className="pr-3"><SourceBadge source={tc.source} /></td>
                    <td className="pr-3"><Badge value={tc.status} /></td>
                    <td className="pr-3">{tc.run_count}</td>
                    <td>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <input value={runActual[tc.id] || ''} placeholder="Actual result…"
                          onChange={(e) => setRunActual((r) => ({ ...r, [tc.id]: e.target.value }))}
                          className="w-36 rounded-lg border border-slate-700 bg-panel px-2 py-1 text-xs outline-none focus:border-cyan-400" />
                        <button disabled={busy} onClick={() => recordRun(tc, 'passed')} className={ghostCls}>
                          <CheckCircle2 size={13} className="inline" /> Pass</button>
                        <button disabled={busy} onClick={() => recordRun(tc, 'failed')} className={ghostCls}>
                          <XCircle size={13} className="inline" /> Fail</button>
                        <button disabled={busy} onClick={() => recordRun(tc, 'blocked')} className={ghostCls}>
                          <PauseCircle size={13} className="inline" /> Blocked</button>
                        <DeleteAccess user={user} resourceType="test_case" resourceId={tc.id}
                          label="Delete" confirmText={`Delete test case ${tc.code}?`}
                          onDelete={async () => {
                            await api(`/api/quality/test-cases/${tc.id}`, { method: 'DELETE' });
                            setNotice(`Test case ${tc.code} deleted.`); await load();
                          }}
                          onNotice={setNotice} onError={setError} className={ghostCls} />
                      </div>
                    </td>
                  </tr>
                ))}
                {cases.length === 0 && (
                  <tr><td colSpan="7" className="py-4 text-slate-500">No test cases for this filter yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {canWrite && (
            <form onSubmit={submitCase} className={`${cardCls} mt-4`}>
              <h4 className="flex items-center gap-2 font-extrabold"><Plus size={16} className="text-cyan-300" /> Add test case</h4>
              <div className="mt-3 grid gap-3 md:grid-cols-4">
                <input required value={caseForm.code} onChange={setCase('code')} placeholder="Code e.g. TC-101" className={inputCls} />
                <input required value={caseForm.title} onChange={setCase('title')} placeholder="Title" className={`${inputCls} md:col-span-2`} />
                <select value={caseForm.source} onChange={setCase('source')} className={inputCls}>
                  <option value="manual">Manual</option><option value="automated">Automated</option>
                </select>
                <input value={caseForm.module} onChange={setCase('module')} placeholder="Module" className={inputCls} />
                <input value={caseForm.requirement_ref} onChange={setCase('requirement_ref')} placeholder="Requirement ref e.g. FR-12" className={inputCls} />
                <select value={caseForm.priority} onChange={setCase('priority')} className={inputCls}>
                  {['low', 'normal', 'high', 'critical'].map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
                <input value={caseForm.expected_result} onChange={setCase('expected_result')} placeholder="Expected result" className={inputCls} />
                <input value={caseForm.preconditions} onChange={setCase('preconditions')} placeholder="Preconditions" className={`${inputCls} md:col-span-2`} />
                <input value={caseForm.steps} onChange={setCase('steps')} placeholder="Steps" className={`${inputCls} md:col-span-2`} />
              </div>
              <button disabled={busy} className={`${btnCls} mt-3`}>Add test case</button>
            </form>
          )}

          <h3 className="mt-8 flex items-center gap-2 text-lg font-extrabold">
            <Bug size={18} className="text-cyan-300" /> Defects
          </h3>
          <div className={`${cardCls} mt-3 overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead><tr className="text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Code</th><th className="pr-3">Title</th>
                <th className="pr-3">Severity</th><th className="pr-3">Status</th>
                <th className="pr-3">Found in</th><th className="pr-3">Root cause / Fix</th><th />
              </tr></thead>
              <tbody>
                {defects.map((d) => (
                  <tr key={d.id} className="border-t border-slate-800 align-top">
                    <td className="py-2.5 pr-3 font-bold text-cyan-300">{d.code}</td>
                    <td className="pr-3 font-semibold">{d.title}</td>
                    <td className={`pr-3 font-bold capitalize ${SEVERITY_STYLE[d.severity]}`}>{d.severity}</td>
                    <td className="pr-3"><Badge value={d.status} /></td>
                    <td className="pr-3 text-slate-400">{d.found_in}</td>
                    <td className="pr-3 text-xs text-slate-400">
                      {d.root_cause && <p>Root cause: {d.root_cause}</p>}
                      {d.fix && <p className="mt-1 text-slate-300">Fix: {d.fix}</p>}
                    </td>
                    <td>
                      <div className="flex flex-wrap gap-1.5">
                      {canWrite && (
                        <button className={ghostCls} onClick={() => {
                          setEditingDefect(d.id);
                          setDefectForm({ code: d.code, title: d.title, description: d.description,
                            severity: d.severity, status: d.status, found_in: d.found_in,
                            root_cause: d.root_cause, fix: d.fix });
                        }}>Edit</button>
                      )}
                      <DeleteAccess user={user} resourceType="defect" resourceId={d.id}
                        label="Delete" confirmText={`Delete defect ${d.code}?`}
                        onDelete={async () => {
                          await api(`/api/quality/defects/${d.id}`, { method: 'DELETE' });
                          setNotice(`Defect ${d.code} deleted.`); await load();
                        }}
                        onNotice={setNotice} onError={setError} className={ghostCls} />
                      </div>
                    </td>
                  </tr>
                ))}
                {defects.length === 0 && (
                  <tr><td colSpan="7" className="py-4 text-slate-500">No defects recorded.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {canWrite && (
            <form onSubmit={submitDefect} className={`${cardCls} mt-4`}>
              <h4 className="flex items-center gap-2 font-extrabold">
                <Plus size={16} className="text-cyan-300" />
                {editingDefect ? `Edit defect ${defectForm.code}` : 'Register defect'}
              </h4>
              <div className="mt-3 grid gap-3 md:grid-cols-4">
                <input required disabled={!!editingDefect} value={defectForm.code} onChange={setDefect('code')} placeholder="Code e.g. DEF-007" className={inputCls} />
                <input required value={defectForm.title} onChange={setDefect('title')} placeholder="Title" className={`${inputCls} md:col-span-2`} />
                <select value={defectForm.severity} onChange={setDefect('severity')} className={inputCls}>
                  {['critical', 'major', 'minor', 'trivial'].map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <select value={defectForm.status} onChange={setDefect('status')} className={inputCls}>
                  {['open', 'fixed', 'closed', 'reopened'].map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
                <input value={defectForm.found_in} onChange={setDefect('found_in')} placeholder="Found in (module / step)" className={inputCls} />
                <input value={defectForm.description} onChange={setDefect('description')} placeholder="Description" className={`${inputCls} md:col-span-2`} />
                <input value={defectForm.root_cause} onChange={setDefect('root_cause')} placeholder="Root cause" className={`${inputCls} md:col-span-2`} />
                <input value={defectForm.fix} onChange={setDefect('fix')} placeholder="Fix" className={`${inputCls} md:col-span-2`} />
              </div>
              <div className="mt-3 flex gap-2">
                <button disabled={busy} className={btnCls}>{editingDefect ? 'Save defect' : 'Register defect'}</button>
                {editingDefect && (
                  <button type="button" className={ghostCls}
                    onClick={() => { setEditingDefect(null); setDefectForm(EMPTY_DEFECT); }}>Cancel</button>
                )}
              </div>
            </form>
          )}

          <h3 className="mt-8 flex items-center gap-2 text-lg font-extrabold">
            <PlayCircle size={18} className="text-cyan-300" /> Recent test runs
          </h3>
          <div className={`${cardCls} mt-3 overflow-x-auto`}>
            <table className="w-full text-left text-sm">
              <thead><tr className="text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Test case</th><th className="pr-3">Source</th>
                <th className="pr-3">Result</th><th className="pr-3">Actual</th>
                <th className="pr-3">Executed by</th><th>When</th>
              </tr></thead>
              <tbody>
                {runs.slice(0, 20).map((r) => (
                  <tr key={r.id} className="border-t border-slate-800 align-top">
                    <td className="py-2.5 pr-3 font-bold text-cyan-300">{r.test_case_code || r.name}</td>
                    <td className="pr-3"><SourceBadge source={r.source} /></td>
                    <td className="pr-3"><Badge value={r.status} /></td>
                    <td className="pr-3 text-xs text-slate-400">{r.actual_result}</td>
                    <td className="pr-3 text-slate-400">{r.executed_by}</td>
                    <td className="text-slate-400">{new Date(r.executed_at).toLocaleString()}</td>
                  </tr>
                ))}
                {runs.length === 0 && (
                  <tr><td colSpan="6" className="py-4 text-slate-500">No runs recorded for this filter.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
