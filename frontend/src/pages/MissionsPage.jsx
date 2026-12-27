import { useCallback, useEffect, useState } from 'react';
import { Plus, Search, Copy, X, Pencil, CalendarClock, Plane, User as UserIcon } from 'lucide-react';
import { api } from '../services/api.js';

const CATEGORIES = {
  agriculture: 'Agriculture Monitoring',
  flood_assessment: 'Flood Assessment',
  infrastructure_inspection: 'Infrastructure Inspection',
  environmental_monitoring: 'Environmental Monitoring',
  search_and_rescue: 'Search & Rescue Assessment',
};
const STATUSES = ['created', 'validated', 'assigned', 'scheduled', 'running', 'completed', 'failed', 'cancelled'];
const statusStyle = {
  created: 'border-slate-500/40 bg-slate-500/10 text-slate-300',
  validated: 'border-sky-500/40 bg-sky-500/10 text-sky-300',
  assigned: 'border-indigo-500/40 bg-indigo-500/10 text-indigo-300',
  scheduled: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
  running: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  completed: 'border-emerald-600/50 bg-emerald-600/20 text-emerald-200',
  failed: 'border-red-500/40 bg-red-500/10 text-red-300',
  cancelled: 'border-slate-600 bg-slate-700/30 text-slate-400',
};
const NEXT = {
  created: [['validated', '✓ Validate'], ['cancelled', 'Cancel']],
  validated: [['cancelled', 'Cancel']],
  assigned: [['scheduled', '🗓 Schedule'], ['cancelled', 'Cancel']],
  scheduled: [['running', '▶ Start'], ['cancelled', 'Cancel']],
  running: [['completed', '✓ Complete'], ['failed', '✗ Fail']],
  completed: [], failed: [], cancelled: [],
};
const emptyForm = {
  title: '', category: 'flood_assessment', description: '', priority: 'normal',
  altitude_m: 120, speed_kmh: 45, battery_reserve_percent: 20,
  scheduled_start: '', scheduled_end: '',
};

export default function MissionsPage({ user }) {
  const canWrite = user.role === 'admin' || user.role === 'planner';
  const canOperate = user.role === 'admin' || user.role === 'operator';
  const PLAN_NEXT = ['validated', 'scheduled', 'cancelled'];
  const [missions, setMissions] = useState([]);
  const [drones, setDrones] = useState([]);
  const [people, setPeople] = useState([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [category, setCategory] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState(null);
  const [assignFor, setAssignFor] = useState(null);
  const [assignDrone, setAssignDrone] = useState('');
  const [assignOperator, setAssignOperator] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search) params.set('search', search);
      if (status) params.set('status', status);
      if (category) params.set('category', category);
      setMissions(await api(`/api/missions?${params}`));
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  }, [search, status, category]);

  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [load]);
  useEffect(() => {
    api('/api/drones').then(setDrones).catch(() => {});
    if (canWrite) api('/api/users/directory').then(setPeople).catch(() => {});
  }, [canWrite]);

  async function act(fn, success) {
    setError(''); setNotice('');
    try { await fn(); setNotice(success); load(); }
    catch (e) { setError(e.message); }
  }

  async function saveMission(e) {
    e.preventDefault();
    const payload = {
      ...form,
      altitude_m: Number(form.altitude_m), speed_kmh: Number(form.speed_kmh),
      battery_reserve_percent: Number(form.battery_reserve_percent),
      scheduled_start: form.scheduled_start || null,
      scheduled_end: form.scheduled_end || null,
    };
    await act(async () => {
      if (form.id) await api(`/api/missions/${form.id}`, { method: 'PATCH', body: JSON.stringify(payload) });
      else await api('/api/missions', { method: 'POST', body: JSON.stringify(payload) });
      setForm(null);
    }, form.id ? 'Mission updated.' : `Mission "${payload.title}" created.`);
  }

  const transition = (m, to) => {
    if (to === 'cancelled' && !window.confirm(`Cancel mission "${m.title}"?`)) return;
    act(() => api(`/api/missions/${m.id}/transition`, {
      method: 'POST', body: JSON.stringify({ to_status: to }),
    }), `"${m.title}" → ${to}.`);
  };

  async function submitAssign(e) {
    e.preventDefault();
    await act(async () => {
      await api(`/api/missions/${assignFor.id}/assign`, {
        method: 'POST',
        body: JSON.stringify({
          drone_id: Number(assignDrone),
          operator_id: assignOperator ? Number(assignOperator) : null,
        }),
      });
      setAssignFor(null);
    }, `Drone assigned to "${assignFor.title}".`);
  }

  const field = (label, key, props = {}) => (
    <label className="block text-xs font-semibold text-slate-300">{label}
      <input value={form[key] ?? ''} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400" {...props} />
    </label>
  );
  const select = (label, key, options) => (
    <label className="block text-xs font-semibold text-slate-300">{label}
      <select value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400">
        {options}
      </select>
    </label>
  );

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold">Mission Management</h2>
          <p className="mt-1 text-sm text-slate-400">
            {missions.length} mission(s) · lifecycle: Created → Validated → Assigned → Scheduled → Running → Completed
          </p>
        </div>
        {canWrite && (
          <button onClick={() => setForm({ ...emptyForm })}
            className="flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-extrabold text-slate-950">
            <Plus size={16} /> New Mission
          </button>
        )}
      </div>

      <div className="mt-5 flex flex-wrap gap-3">
        <div className="relative min-w-52 flex-1">
          <Search size={16} className="absolute left-3 top-3 text-slate-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search missions…"
            className="w-full rounded-xl border border-slate-700 bg-panel py-2.5 pl-9 pr-3 text-sm outline-none focus:border-cyan-400" />
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-slate-700 bg-panel px-3 py-2.5 text-sm capitalize outline-none focus:border-cyan-400">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={category} onChange={(e) => setCategory(e.target.value)}
          className="rounded-xl border border-slate-700 bg-panel px-3 py-2.5 text-sm outline-none focus:border-cyan-400">
          <option value="">All categories</option>
          {Object.entries(CATEGORIES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      </div>

      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{notice}</p>}

      {loading ? <p className="mt-10 text-slate-400">Loading missions…</p>
        : missions.length === 0 ? (
          <div className="mt-10 rounded-3xl border border-dashed border-slate-700 p-10 text-center text-slate-400">
            No missions yet. {canWrite ? 'Click “New Mission” to create the first one.' : 'Missions assigned to you will appear here.'}
          </div>
        ) : (
          <div className="mt-6 space-y-3">
            {missions.map((m) => (
              <article key={m.id} className="rounded-3xl border border-slate-800 bg-slate2 p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="font-extrabold">{m.title}</h3>
                    <p className="mt-0.5 text-xs text-slate-400">
                      {CATEGORIES[m.category] || m.category} · priority {m.priority} ·
                      altitude {m.altitude_m} m · speed {m.speed_kmh} km/h · reserve {m.battery_reserve_percent}%
                    </p>
                    {m.description && <p className="mt-2 max-w-2xl text-sm text-slate-300">{m.description}</p>}
                    <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-400">
                      {m.drone_code && <span className="flex items-center gap-1"><Plane size={13} /> {m.drone_code}</span>}
                      {m.operator_name && <span className="flex items-center gap-1"><UserIcon size={13} /> {m.operator_name}</span>}
                      {m.scheduled_start && (
                        <span className="flex items-center gap-1">
                          <CalendarClock size={13} /> {new Date(m.scheduled_start).toLocaleString()}
                          {m.scheduled_end ? ` → ${new Date(m.scheduled_end).toLocaleString()}` : ''}
                        </span>
                      )}
                      <span>{m.waypoint_count} waypoint(s)</span>
                    </div>
                  </div>
                  <span className={`rounded-full border px-3 py-1 text-[11px] font-bold capitalize ${statusStyle[m.status]}`}>
                    {m.status}
                  </span>
                </div>
                {(canWrite || canOperate) && (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {NEXT[m.status]
                      .filter(([to]) => (PLAN_NEXT.includes(to) ? canWrite : canOperate))
                      .map(([to, label]) => (
                      <button key={to} onClick={() => transition(m, to)}
                        className={`rounded-lg border px-3 py-1.5 text-xs font-bold ${to === 'cancelled'
                          ? 'border-slate-700 hover:border-red-400 hover:text-red-300'
                          : 'border-cyan-500/50 text-cyan-300 hover:bg-cyan-500/10'}`}>
                        {label}
                      </button>
                    ))}
                    {canWrite && (m.status === 'validated' || m.status === 'assigned') && (
                      <button onClick={() => { setAssignFor(m); setAssignDrone(''); setAssignOperator(''); }}
                        className="rounded-lg border border-indigo-500/50 px-3 py-1.5 text-xs font-bold text-indigo-300 hover:bg-indigo-500/10">
                        🚁 Assign Drone
                      </button>
                    )}
                    {canWrite && !['running', 'completed', 'failed', 'cancelled'].includes(m.status) && (
                      <button onClick={() => setForm({
                        ...m,
                        scheduled_start: m.scheduled_start ? m.scheduled_start.slice(0, 16) : '',
                        scheduled_end: m.scheduled_end ? m.scheduled_end.slice(0, 16) : '',
                      })}
                        className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-cyan-400">
                        <Pencil size={13} /> Edit
                      </button>
                    )}
                    {canWrite && (
                    <button onClick={() => act(
                      () => api(`/api/missions/${m.id}/duplicate`, { method: 'POST' }),
                      `Duplicated "${m.title}".`)}
                      className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-cyan-400">
                      <Copy size={13} /> Duplicate
                    </button>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        )}

      {form && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={saveMission} className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-3xl border border-slate-700 bg-slate2 p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold">{form.id ? 'Edit Mission' : 'New Mission'}</h3>
              <button type="button" onClick={() => setForm(null)}><X size={18} /></button>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              <div className="col-span-2">{field('Mission title', 'title', { required: true, placeholder: 'e.g. Lahore Flood Assessment' })}</div>
              {select('Category', 'category',
                Object.entries(CATEGORIES).map(([v, l]) => <option key={v} value={v}>{l}</option>))}
              {select('Priority', 'priority',
                ['low', 'normal', 'high', 'critical'].map((p) => <option key={p} value={p}>{p}</option>))}
              <div className="col-span-2">{field('Description', 'description', { placeholder: 'What should this mission assess?' })}</div>
              {field('Altitude (m)', 'altitude_m', { type: 'number', min: 1, max: 500, required: true })}
              {field('Speed (km/h)', 'speed_kmh', { type: 'number', min: 1, max: 200, required: true })}
              {field('Battery reserve %', 'battery_reserve_percent', { type: 'number', min: 0, max: 90, required: true })}
              <span />
              {field('Scheduled start', 'scheduled_start', { type: 'datetime-local' })}
              {field('Scheduled end', 'scheduled_end', { type: 'datetime-local' })}
            </div>
            {error && <p className="mt-3 text-sm text-red-300">{error}</p>}
            <button className="mt-5 w-full rounded-xl bg-cyan-400 py-3 font-extrabold text-slate-950">
              {form.id ? 'Save changes' : 'Create mission'}
            </button>
          </form>
        </div>
      )}

      {assignFor && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={submitAssign} className="w-full max-w-md rounded-3xl border border-slate-700 bg-slate2 p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold">Assign drone</h3>
              <button type="button" onClick={() => setAssignFor(null)}><X size={18} /></button>
            </div>
            <p className="mt-1 text-sm text-slate-400">{assignFor.title}</p>
            <label className="mt-4 block text-xs font-semibold text-slate-300">Drone
              <select value={assignDrone} onChange={(e) => setAssignDrone(e.target.value)} required
                className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400">
                <option value="">Select a drone…</option>
                {drones.map((d) => (
                  <option key={d.id} value={d.id} disabled={d.status !== 'available'}>
                    {d.code} · {d.name} — battery {d.battery_percent}% · {d.status.replace('_', ' ')}
                  </option>
                ))}
              </select>
            </label>
            <label className="mt-3 block text-xs font-semibold text-slate-300">Operator (optional)
              <select value={assignOperator} onChange={(e) => setAssignOperator(e.target.value)}
                className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400">
                <option value="">No operator</option>
                {people.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.role})</option>)}
              </select>
            </label>
            {error && <p className="mt-3 text-sm text-red-300">{error}</p>}
            <button className="mt-5 w-full rounded-xl bg-cyan-400 py-3 font-extrabold text-slate-950">
              Assign drone
            </button>
            <p className="mt-3 text-xs text-slate-500">
              Only available drones can be assigned — maintenance / in-mission drones are disabled here and also rejected by the backend.
            </p>
          </form>
        </div>
      )}
    </div>
  );
}
