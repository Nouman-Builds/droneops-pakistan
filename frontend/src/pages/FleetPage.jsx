import { useCallback, useEffect, useState } from 'react';
import { Plus, Search, Wrench, Pencil, Ban, X, Battery, HeartPulse, Timer, Weight } from 'lucide-react';
import { api } from '../services/api.js';

const STATUSES = ['available', 'in_mission', 'maintenance', 'inactive'];
const statusStyle = {
  available: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  in_mission: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
  maintenance: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  inactive: 'border-slate-600 bg-slate-700/30 text-slate-400',
};
const emptyForm = {
  code: '', name: '', model: '', battery_percent: 100, battery_health: 100,
  max_flight_minutes: 40, payload_capacity_kg: 2, status: 'available',
};

// Battery colours
const BATTERY_GOOD = 60;
const BATTERY_LOW = 30;

function batteryColor(value) {
  if (value >= BATTERY_GOOD) return 'bg-emerald-400';
  if (value >= BATTERY_LOW) return 'bg-amber-400';
  return 'bg-red-400';
}

function BatteryBar({ value, label }) {
  const color = batteryColor(value);
  return (
    <div>
      <div className="flex justify-between text-[11px] text-slate-400"><span>{label}</span><span className="font-bold text-slate-200">{value}%</span></div>
      <div className="mt-1 h-2 rounded-full bg-slate-800">
        <div className={`h-2 rounded-full ${color}`} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
      </div>
    </div>
  );
}

export default function FleetPage({ user }) {
  const isAdmin = user.role === 'admin';
  const [drones, setDrones] = useState([]);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [form, setForm] = useState(null);
  const [detail, setDetail] = useState(null);
  const [maintenance, setMaintenance] = useState([]);
  const [maintText, setMaintText] = useState('');

  const load = useCallback(async () => {
    setLoading(true); setError('');
    try {
      const params = new URLSearchParams();
      if (search) params.set('search', search);
      if (status) params.set('status', status);
      setDrones(await api(`/api/drones?${params}`));
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  }, [search, status]);

  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [load]);

  async function saveDrone(e) {
    e.preventDefault(); setError(''); setNotice('');
    const payload = {
      ...form,
      battery_percent: Number(form.battery_percent),
      battery_health: Number(form.battery_health),
      max_flight_minutes: Number(form.max_flight_minutes),
      payload_capacity_kg: Number(form.payload_capacity_kg),
    };
    try {
      if (form.id) {
        const { code, ...rest } = payload;
        await api(`/api/drones/${form.id}`, { method: 'PATCH', body: JSON.stringify(rest) });
        setNotice(`Drone ${form.code} updated — new values are live everywhere.`);
      } else {
        await api('/api/drones', { method: 'POST', body: JSON.stringify(payload) });
        setNotice(`Drone ${payload.code.toUpperCase()} added to the fleet.`);
      }
      setForm(null); load();
    } catch (err) { setError(err.message); }
  }

  async function deactivate(drone) {
    if (!window.confirm(`Deactivate ${drone.code} (${drone.name})? History is preserved.`)) return;
    try {
      await api(`/api/drones/${drone.id}`, { method: 'DELETE' });
      setNotice(`${drone.code} deactivated.`); setDetail(null); load();
    } catch (err) { setError(err.message); }
  }

  async function openDetail(drone) {
    setDetail(drone); setMaintText('');
    try { setMaintenance(await api(`/api/drones/${drone.id}/maintenance`)); }
    catch (err) { setError(err.message); }
  }

  async function addMaintenance(e) {
    e.preventDefault();
    try {
      await api(`/api/drones/${detail.id}/maintenance`, {
        method: 'POST', body: JSON.stringify({ description: maintText }),
      });
      setNotice(`Maintenance recorded for ${detail.code}.`);
      openDetail(detail); load();
    } catch (err) { setError(err.message); }
  }

  const field = (label, key, props = {}) => (
    <label className="block text-xs font-semibold text-slate-300">{label}
      <input value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })}
        className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400" {...props} />
    </label>
  );

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-2xl font-extrabold">Fleet Management</h2>
          <p className="mt-1 text-sm text-slate-400">{drones.length} drone(s) · all records live from the database</p>
        </div>
        {isAdmin && (
          <button onClick={() => setForm({ ...emptyForm })}
            className="flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-extrabold text-slate-950">
            <Plus size={16} /> Add Drone
          </button>
        )}
      </div>

      <div className="mt-5 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-52">
          <Search size={16} className="absolute left-3 top-3 text-slate-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search code, name or model…"
            className="w-full rounded-xl border border-slate-700 bg-panel py-2.5 pl-9 pr-3 text-sm outline-none focus:border-cyan-400" />
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)}
          className="rounded-xl border border-slate-700 bg-panel px-3 py-2.5 text-sm capitalize outline-none focus:border-cyan-400">
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
        </select>
      </div>

      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{notice}</p>}

      {loading ? <p className="mt-10 text-slate-400">Loading fleet…</p>
        : drones.length === 0 ? (
          <div className="mt-10 rounded-3xl border border-dashed border-slate-700 p-10 text-center text-slate-400">
            No drones match. {isAdmin ? 'Click “Add Drone” to register the first one.' : 'Ask an administrator to register drones.'}
          </div>
        ) : (
          <div className="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {drones.map((d) => (
              <article key={d.id} className="rounded-3xl border border-slate-800 bg-slate2 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="font-extrabold">{d.code} · {d.name}</h3>
                    <p className="text-xs text-slate-400">{d.model || '—'}</p>
                  </div>
                  <span className={`rounded-full border px-2.5 py-1 text-[11px] font-bold capitalize ${statusStyle[d.status]}`}>
                    {d.status.replace('_', ' ')}
                  </span>
                </div>
                <div className="mt-4 space-y-3">
                  <BatteryBar value={d.battery_percent} label="Battery" />
                  <BatteryBar value={d.battery_health} label="Battery health" />
                </div>
                <div className="mt-4 flex gap-4 text-xs text-slate-400">
                  <span className="flex items-center gap-1"><Timer size={13} /> {d.max_flight_minutes} min</span>
                  <span className="flex items-center gap-1"><Weight size={13} /> {d.payload_capacity_kg} kg</span>
                  <span className="flex items-center gap-1"><Battery size={13} /> {d.battery_percent}%</span>
                  <span className="flex items-center gap-1"><HeartPulse size={13} /> {d.battery_health}%</span>
                </div>
                <div className="mt-5 flex gap-2">
                  <button onClick={() => openDetail(d)}
                    className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-cyan-400">
                    <Wrench size={13} /> Maintenance
                  </button>
                  {isAdmin && (
                    <>
                      <button onClick={() => setForm({ ...d })}
                        className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-cyan-400">
                        <Pencil size={13} /> Edit
                      </button>
                      <button onClick={() => deactivate(d)}
                        className="flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-red-400 hover:text-red-300">
                        <Ban size={13} /> Deactivate
                      </button>
                    </>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}

      {form && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/70 p-4">
          <form onSubmit={saveDrone} className="w-full max-w-lg rounded-3xl border border-slate-700 bg-slate2 p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold">{form.id ? `Edit ${form.code}` : 'Add Drone'}</h3>
              <button type="button" onClick={() => setForm(null)}><X size={18} /></button>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-3">
              {field('Drone code (e.g. D-005)', 'code', { required: true, disabled: !!form.id })}
              {field('Name', 'name', { required: true })}
              {field('Model', 'model')}
              <label className="block text-xs font-semibold text-slate-300">Status
                <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm capitalize outline-none focus:border-cyan-400">
                  {STATUSES.map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
                </select>
              </label>
              {field('Battery % (0–100)', 'battery_percent', { type: 'number', min: 0, max: 100, required: true })}
              {field('Battery health % (0–100)', 'battery_health', { type: 'number', min: 0, max: 100, required: true })}
              {field('Max flight (minutes)', 'max_flight_minutes', { type: 'number', min: 1, required: true })}
              {field('Payload capacity (kg)', 'payload_capacity_kg', { type: 'number', min: 0, step: '0.1', required: true })}
            </div>
            {error && <p className="mt-3 text-sm text-red-300">{error}</p>}
            <button className="mt-5 w-full rounded-xl bg-cyan-400 py-3 font-extrabold text-slate-950">
              {form.id ? 'Save changes' : 'Add drone'}
            </button>
          </form>
        </div>
      )}

      {detail && (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/70 p-4">
          <div className="w-full max-w-lg rounded-3xl border border-slate-700 bg-slate2 p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-extrabold">{detail.code} · {detail.name}</h3>
              <button onClick={() => setDetail(null)}><X size={18} /></button>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Last maintenance: {detail.last_maintenance_date
                ? new Date(detail.last_maintenance_date).toLocaleString() : 'never recorded'}
            </p>
            <div className="mt-4 max-h-56 space-y-2 overflow-y-auto">
              {maintenance.length === 0
                ? <p className="text-sm text-slate-400">No maintenance records yet.</p>
                : maintenance.map((m) => (
                  <div key={m.id} className="rounded-xl border border-slate-800 bg-panel p-3 text-sm">
                    <p>{m.description}</p>
                    <p className="mt-1 text-xs text-slate-500">{new Date(m.performed_at).toLocaleString()}</p>
                  </div>
                ))}
            </div>
            {isAdmin && (
              <form onSubmit={addMaintenance} className="mt-4 flex gap-2">
                <input value={maintText} onChange={(e) => setMaintText(e.target.value)} required minLength={3}
                  placeholder="e.g. Replaced propellers, calibrated compass"
                  className="flex-1 rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400" />
                <button className="rounded-xl bg-cyan-400 px-4 text-sm font-extrabold text-slate-950">Add</button>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
