import { useCallback, useEffect, useState } from 'react';
import { FlaskConical, Plus, Trash2, Play, Trophy, Ban, History, MapPin } from 'lucide-react';
import { api } from '../services/api.js';
import DeleteAccess from '../components/DeleteAccess.jsx';

const inputCls = 'mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 outline-none focus:border-cyan-400';
const labelCls = 'block text-sm font-semibold text-slate-300';
const CATEGORIES = ['flood_assessment', 'agriculture', 'infrastructure_inspection',
  'environmental_monitoring', 'search_and_rescue'];
const PRIORITIES = ['critical', 'high', 'normal', 'low'];

export default function ScenarioLabPage({ user }) {
  const canWrite = user.role === 'admin' || user.role === 'planner';
  const [scenarios, setScenarios] = useState([]);
  const [scenarioId, setScenarioId] = useState('');
  const [locations, setLocations] = useState([]);
  const [params, setParams] = useState(null);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ title: '', description: '', category: 'flood_assessment' });
  const [locForm, setLocForm] = useState({ name: '', latitude: '', longitude: '', priority: 'normal', estimated_duration_minutes: '10' });

  const loadScenarios = useCallback(async (keepId) => {
    const list = await api('/api/scenarios');
    setScenarios(list);
    if (list.length && !keepId) setScenarioId(String(list[0].id));
    return list;
  }, []);

  const loadDetail = useCallback(async (id) => {
    if (!id) { setLocations([]); setParams(null); setHistory([]); return; }
    const [locs, pars, hist] = await Promise.all([
      api(`/api/scenarios/${id}/locations`),
      api(`/api/scenarios/${id}/parameters`),
      api(`/api/scenarios/${id}/results`),
    ]);
    setLocations(locs); setParams(pars); setHistory(hist);
  }, []);

  useEffect(() => { loadScenarios().catch((e) => setError(e.message)); }, [loadScenarios]);
  useEffect(() => { setResult(null); loadDetail(scenarioId).catch((e) => setError(e.message)); }, [scenarioId, loadDetail]);

  const selected = scenarios.find((s) => String(s.id) === String(scenarioId));

  async function run(fn, success) {
    setError(''); setNotice(''); setBusy(true);
    try { const out = await fn(); if (success) setNotice(success); return out; }
    catch (e) { setError(e.message); return null; }
    finally { setBusy(false); }
  }

  async function createScenario(e) {
    e.preventDefault();
    const created = await run(() => api('/api/scenarios', {
      method: 'POST', body: JSON.stringify(form),
    }), 'Scenario created — now add locations.');
    if (created) {
      setForm({ title: '', description: '', category: 'flood_assessment' });
      await loadScenarios(true);
      setScenarioId(String(created.id));
    }
  }

  async function deleteScenario() {
    await api(`/api/scenarios/${scenarioId}`, { method: 'DELETE' });
    setNotice('Scenario deleted.');
    setScenarioId('');
    await loadScenarios();
  }

  async function addLocation(e) {
    e.preventDefault();
    const added = await run(() => api(`/api/scenarios/${scenarioId}/locations`, {
      method: 'POST',
      body: JSON.stringify({
        name: locForm.name, latitude: Number(locForm.latitude),
        longitude: Number(locForm.longitude), priority: locForm.priority,
        estimated_duration_minutes: Number(locForm.estimated_duration_minutes),
      }),
    }), 'Location added.');
    if (added) {
      setLocForm({ name: '', latitude: '', longitude: '', priority: 'normal', estimated_duration_minutes: '10' });
      loadDetail(scenarioId); loadScenarios(true);
    }
  }

  async function removeLocation(id) {
    await api(`/api/scenarios/${scenarioId}/locations/${id}`, { method: 'DELETE' });
    setNotice('Location removed.');
    loadDetail(scenarioId); loadScenarios(true);
  }

  async function saveParams(e) {
    e.preventDefault();
    const saved = await run(() => api(`/api/scenarios/${scenarioId}/parameters`, {
      method: 'PUT',
      body: JSON.stringify({
        battery_reserve_percent: Number(params.battery_reserve_percent),
        required_payload_kg: Number(params.required_payload_kg),
        speed_kmh: Number(params.speed_kmh), altitude_m: Number(params.altitude_m),
        base_name: params.base_name || '',
        base_latitude: params.base_latitude === '' || params.base_latitude === null ? null : Number(params.base_latitude),
        base_longitude: params.base_longitude === '' || params.base_longitude === null ? null : Number(params.base_longitude),
        notes: params.notes || '',
      }),
    }), 'Parameters saved — run Analyze again to see the difference.');
    if (saved) setParams(saved);
  }

  async function analyze() {
    const out = await run(() => api(`/api/scenarios/${scenarioId}/analyze`, { method: 'POST' }));
    if (out) { setResult(out); loadDetail(scenarioId); loadScenarios(true); }
  }

  return (
    <div>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-extrabold"><FlaskConical /> Scenario Lab</h2>
      </div>
      <p className="mt-2 max-w-3xl text-slate-400">
        Describe a problem, add locations, and run Analyze — the system selects the
        best available drone for each location, rejects busy, maintenance, or
        low-battery drones with a stated reason, and saves every run to history.
        This is a simulation; real drone status is not changed.
      </p>
      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-300">{notice}</p>}

      <div className="mt-6 grid gap-6 xl:grid-cols-2">
        <section className="rounded-3xl border border-slate-800 bg-slate2 p-5">
          <label className={labelCls}>Select scenario</label>
          <select value={scenarioId} onChange={(e) => setScenarioId(e.target.value)} className={inputCls}>
            <option value="">— no scenario —</option>
            {scenarios.map((s) => (
              <option key={s.id} value={s.id}>
                {s.title} ({s.location_count} locations · {s.result_count} runs)
              </option>
            ))}
          </select>
          {selected && (
            <div className="mt-3 text-sm text-slate-400">
              <p>{selected.description || 'No description provided.'}</p>
              <p className="mt-1">Category: {selected.category.replaceAll('_', ' ')}</p>
              <div className="mt-3">
                <DeleteAccess user={user} resourceType="scenario" resourceId={selected.id}
                  label="Delete scenario"
                  confirmText={`Delete "${selected.title}"? Its locations and previous results will also be deleted.`}
                  onDelete={deleteScenario}
                  onNotice={setNotice} onError={setError} />
              </div>
            </div>
          )}

          {canWrite && (
            <form onSubmit={createScenario} className="mt-6 border-t border-slate-800 pt-5">
              <h3 className="font-extrabold">Create a new scenario</h3>
              <label className={`${labelCls} mt-3`}>Title</label>
              <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g. Lahore flood — 3 areas" className={inputCls} />
              <label className={`${labelCls} mt-3`}>Description</label>
              <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Describe the problem…" className={inputCls} rows={2} />
              <label className={`${labelCls} mt-3`}>Category</label>
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className={inputCls}>
                {CATEGORIES.map((c) => <option key={c} value={c}>{c.replaceAll('_', ' ')}</option>)}
              </select>
              <button disabled={busy} className="mt-4 flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 font-extrabold text-slate-950 disabled:opacity-50">
                <Plus size={16} /> Create scenario
              </button>
            </form>
          )}
          {!canWrite && <p className="mt-4 text-sm text-amber-300">Operator is read-only here — only an Admin or Planner can create or analyze scenarios. Delete is Admin-only; request one-time access if needed.</p>}
        </section>

        <section className="rounded-3xl border border-slate-800 bg-slate2 p-5">
          <h3 className="flex items-center gap-2 font-extrabold"><MapPin size={18} /> Locations ({locations.length})</h3>
          {locations.length === 0 && <p className="mt-3 text-sm text-slate-400">No locations yet — add a location first, then Analyze can run.</p>}
          <ul className="mt-3 space-y-2">
            {locations.map((l) => (
              <li key={l.id} className="flex items-center justify-between rounded-2xl border border-slate-800 bg-panel px-4 py-3">
                <div>
                  <p className="font-bold">{l.name}
                    <span className="ml-2 rounded-full border border-amber-500/40 bg-amber-500/10 px-2 py-0.5 text-xs font-bold capitalize text-amber-300">{l.priority}</span>
                  </p>
                  <p className="text-xs text-slate-400">{l.latitude}, {l.longitude} · on-site {l.estimated_duration_minutes} min</p>
                </div>
                <DeleteAccess user={user} resourceType="scenario_location" resourceId={l.id}
                  iconOnly label="Remove location"
                  confirmText={`Remove location "${l.name}"?`}
                  onDelete={() => removeLocation(l.id)}
                  onNotice={setNotice} onError={setError}
                  className="flex items-center gap-1 rounded-lg border border-slate-700 p-2 hover:border-red-400 hover:text-red-300 disabled:opacity-50" />
              </li>
            ))}
          </ul>

          {canWrite && selected && (
            <form onSubmit={addLocation} className="mt-5 border-t border-slate-800 pt-4">
              <h4 className="font-bold">Add location</h4>
              <div className="grid gap-3 sm:grid-cols-2">
                <div><label className={`${labelCls} mt-2`}>Name</label>
                  <input required value={locForm.name} onChange={(e) => setLocForm({ ...locForm, name: e.target.value })}
                    placeholder="e.g. Shahdara" className={inputCls} /></div>
                <div><label className={`${labelCls} mt-2`}>Priority</label>
                  <select value={locForm.priority} onChange={(e) => setLocForm({ ...locForm, priority: e.target.value })} className={inputCls}>
                    {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                  </select></div>
                <div><label className={`${labelCls} mt-2`}>Latitude</label>
                  <input required type="number" step="any" min="-90" max="90" value={locForm.latitude}
                    onChange={(e) => setLocForm({ ...locForm, latitude: e.target.value })} placeholder="31.5204" className={inputCls} /></div>
                <div><label className={`${labelCls} mt-2`}>Longitude</label>
                  <input required type="number" step="any" min="-180" max="180" value={locForm.longitude}
                    onChange={(e) => setLocForm({ ...locForm, longitude: e.target.value })} placeholder="74.3587" className={inputCls} /></div>
                <div><label className={`${labelCls} mt-2`}>On-site duration (min)</label>
                  <input type="number" step="any" min="0" value={locForm.estimated_duration_minutes}
                    onChange={(e) => setLocForm({ ...locForm, estimated_duration_minutes: e.target.value })} className={inputCls} /></div>
              </div>
              <button disabled={busy} className="mt-4 flex items-center gap-2 rounded-xl border border-cyan-500/50 px-4 py-2.5 font-extrabold text-cyan-300 disabled:opacity-50">
                <Plus size={16} /> Add location
              </button>
            </form>
          )}
        </section>
      </div>

      {selected && params && (
        <section className="mt-6 rounded-3xl border border-slate-800 bg-slate2 p-5">
          <h3 className="font-extrabold">Parameters</h3>
          <p className="mt-1 text-sm text-slate-400">
            Each location is a round trip from the base (base → location → base) plus on-site time.
            Leave the base coordinates empty to use the first location as the base.
          </p>
          <form onSubmit={saveParams} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[['battery_reserve_percent', 'Battery reserve %'], ['required_payload_kg', 'Required payload (kg)'],
              ['speed_kmh', 'Speed (km/h)'], ['altitude_m', 'Altitude (m)']].map(([key, label]) => (
              <div key={key}><label className={labelCls}>{label}</label>
                <input type="number" step="any" disabled={!canWrite} value={params[key]}
                  onChange={(e) => setParams({ ...params, [key]: e.target.value })} className={inputCls} /></div>
            ))}
            <div><label className={labelCls}>Base name (optional)</label>
              <input disabled={!canWrite} value={params.base_name || ''}
                onChange={(e) => setParams({ ...params, base_name: e.target.value })}
                placeholder="e.g. Lahore base" className={inputCls} /></div>
            <div><label className={labelCls}>Base latitude (optional)</label>
              <input type="number" step="any" disabled={!canWrite} value={params.base_latitude ?? ''}
                onChange={(e) => setParams({ ...params, base_latitude: e.target.value })} className={inputCls} /></div>
            <div><label className={labelCls}>Base longitude (optional)</label>
              <input type="number" step="any" disabled={!canWrite} value={params.base_longitude ?? ''}
                onChange={(e) => setParams({ ...params, base_longitude: e.target.value })} className={inputCls} /></div>
          </form>
          <div className="mt-5 flex flex-wrap gap-3">
            {canWrite && (
              <button onClick={saveParams} disabled={busy}
                className="rounded-xl border border-slate-700 px-4 py-2.5 font-extrabold hover:border-cyan-400">
                Save parameters
              </button>
            )}
            <button onClick={analyze} disabled={busy || !canWrite || locations.length === 0}
              className="flex items-center gap-2 rounded-xl bg-cyan-400 px-5 py-2.5 font-extrabold text-slate-950 disabled:opacity-50">
              <Play size={16} /> Analyze
            </button>
          </div>
        </section>
      )}

      {result && (
        <section className="mt-6 rounded-3xl border border-cyan-500/30 bg-slate2 p-5">
          <h3 className="font-extrabold">Analysis result — run #{result.result_id}</h3>
          <p className="mt-2 rounded-2xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-200">{result.summary}</p>
          <p className="mt-2 text-xs text-slate-400">Base: {result.base_name} ({result.base_latitude}, {result.base_longitude})</p>
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            {result.locations.map((item) => (
              <article key={item.location_id} className="rounded-2xl border border-slate-800 bg-panel p-4">
                <div className="flex items-center justify-between gap-2">
                  <h4 className="font-extrabold">{item.location_name}
                    <span className="ml-2 text-xs capitalize text-amber-300">{item.priority}</span></h4>
                  {item.feasible
                    ? <span className="flex items-center gap-1 rounded-full bg-cyan-400 px-2.5 py-0.5 text-xs font-extrabold text-slate-950"><Trophy size={12} /> {item.score}/100</span>
                    : <span className="flex items-center gap-1 rounded-full border border-red-500/50 px-2.5 py-0.5 text-xs font-extrabold text-red-300"><Ban size={12} /> Unassigned</span>}
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Round trip {item.distance_km} km · {item.duration_minutes} min
                  {item.feasible && ` · battery needed ${item.battery_required_percent}% · remaining ${item.remaining_battery_percent}%`}
                </p>
                <p className="mt-2 text-sm text-slate-200">{item.explanation}</p>
                <ul className="mt-3 space-y-1 text-xs text-slate-400">
                  {item.candidates.filter((c) => !c.eligible).map((c) => (
                    <li key={c.drone_id}><span className="font-bold text-red-300">{c.drone_code} rejected:</span> {c.reasons.join(' ')}</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
        </section>
      )}

      {selected && (
        <section className="mt-6 rounded-3xl border border-slate-800 bg-slate2 p-5">
          <h3 className="flex items-center gap-2 font-extrabold"><History size={18} /> Previous runs ({history.length})</h3>
          {history.length === 0 && <p className="mt-2 text-sm text-slate-400">No runs yet — run Analyze and the result will be saved here in history.</p>}
          <ul className="mt-3 space-y-3">
            {history.map((runItem) => (
              <li key={runItem.result_id} className="rounded-2xl border border-slate-800 bg-panel p-4">
                <p className="font-bold">Run #{runItem.result_id}
                  <span className="ml-2 text-xs font-normal text-slate-400">{new Date(runItem.created_at).toLocaleString()}</span>
                </p>
                <p className="mt-1 text-sm text-slate-300">{runItem.summary}</p>
                <ul className="mt-2 space-y-1 text-xs text-slate-400">
                  {runItem.assignments.map((a) => (
                    <li key={a.id}>
                      {a.location_name}: {a.feasible
                        ? <span className="text-emerald-300">{a.drone_code} assigned</span>
                        : <span className="text-red-300">unassigned</span>} — {a.explanation}
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
