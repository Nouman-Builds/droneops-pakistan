import { useCallback, useEffect, useState } from 'react';
import { Download, BarChart3 } from 'lucide-react';
import {
  ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  PieChart, Pie, Cell, Legend,
} from 'recharts';
import { api, apiUrl, getToken } from '../services/api.js';

const CATEGORIES = [
  'flood_assessment', 'agriculture', 'infrastructure_inspection',
  'environmental_monitoring', 'search_and_rescue',
];
const STATUSES = ['created', 'validated', 'assigned', 'scheduled', 'running',
  'completed', 'failed', 'cancelled'];
const PIE_COLORS = ['#34d399', '#22d3ee', '#fbbf24', '#64748b'];
const inputCls = 'rounded-xl border border-slate-700 bg-panel px-3 py-2 text-sm outline-none focus:border-cyan-400';
const label = (s) => s.replaceAll('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase());

export default function AnalyticsPage() {
  const [data, setData] = useState(null);
  const [drones, setDrones] = useState([]);
  const [filters, setFilters] = useState(
    { date_from: '', date_to: '', drone_id: '', category: '', status: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const query = useCallback(() => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => { if (v) params.set(k, v); });
    const qs = params.toString();
    return qs ? `?${qs}` : '';
  }, [filters]);

  const load = useCallback(async () => {
    setBusy(true); setError('');
    try { setData(await api(`/api/analytics${query()}`)); }
    catch (e) { setError(e.message); }
    finally { setBusy(false); }
  }, [query]);

  useEffect(() => { load(); }, [load]);
  useEffect(() => { api('/api/drones?include_inactive=true').then(setDrones).catch(() => {}); }, []);

  async function downloadPdf() {
    setError('');
    try {
      const res = await fetch(apiUrl(`/api/analytics/report.pdf${query()}`), {
        headers: { Authorization: `Bearer ${getToken()}` },
      });
      if (!res.ok) throw new Error(`PDF request failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'droneops-analytics-report.pdf';
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) { setError(e.message); }
  }

  const set = (key) => (e) => setFilters((f) => ({ ...f, [key]: e.target.value }));
  const missions = data?.missions;
  const statusData = missions
    ? Object.entries(missions.missions_by_status)
        .map(([status, count]) => ({ name: label(status), count })) : [];
  const categoryData = (data?.by_category || [])
    .map((c) => ({ name: label(c.category), total: c.total, completed: c.completed, failed: c.failed }));
  const fleetData = data ? [
    { name: 'Available', value: data.fleet.available },
    { name: 'In mission', value: data.fleet.in_mission },
    { name: 'Maintenance', value: data.fleet.maintenance },
    { name: 'Inactive', value: data.fleet.inactive },
  ].filter((d) => d.value > 0) : [];

  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="flex items-center gap-2 text-2xl font-extrabold">
          <BarChart3 className="text-cyan-300" /> Analytics &amp; Reporting
        </h2>
        <button onClick={downloadPdf}
          className="ml-auto flex items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-extrabold text-slate-950">
          <Download size={16} /> Download PDF report
        </button>
      </div>
      <p className="mt-2 max-w-3xl text-sm text-slate-400">
        Every figure is computed from saved database records — nothing is hardcoded.
        Filters narrow the missions included; the PDF uses the same filters.
      </p>

      <div className="mt-5 flex flex-wrap items-end gap-3 rounded-2xl border border-slate-800 bg-slate2 p-4">
        <label className="text-xs font-bold text-slate-400">From
          <input type="date" value={filters.date_from} onChange={set('date_from')} className={`${inputCls} mt-1 block`} /></label>
        <label className="text-xs font-bold text-slate-400">To
          <input type="date" value={filters.date_to} onChange={set('date_to')} className={`${inputCls} mt-1 block`} /></label>
        <label className="text-xs font-bold text-slate-400">Drone
          <select value={filters.drone_id} onChange={set('drone_id')} className={`${inputCls} mt-1 block`}>
            <option value="">All drones</option>
            {drones.map((d) => <option key={d.id} value={d.id}>{d.code} · {d.name}</option>)}
          </select></label>
        <label className="text-xs font-bold text-slate-400">Category
          <select value={filters.category} onChange={set('category')} className={`${inputCls} mt-1 block`}>
            <option value="">All categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{label(c)}</option>)}
          </select></label>
        <label className="text-xs font-bold text-slate-400">Status
          <select value={filters.status} onChange={set('status')} className={`${inputCls} mt-1 block`}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </select></label>
        <button onClick={() => setFilters({ date_from: '', date_to: '', drone_id: '', category: '', status: '' })}
          className="rounded-xl border border-slate-700 px-4 py-2 text-sm font-bold hover:border-cyan-400">
          Clear filters
        </button>
        {busy && <span className="text-xs text-slate-500">Loading…</span>}
      </div>

      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}

      {data && (
        <>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            {[
              ['Missions (filtered)', missions.total_missions,
                `${missions.completed} completed · ${missions.failed} failed`],
              ['Completion %', `${missions.completion_percent}%`,
                'Of finished missions (completed + failed)'],
              ['Average duration', `${data.average_duration_minutes} min`,
                `${data.duration_source} · ${data.duration_samples} sample(s)`],
              ['Avg battery used', `${data.battery.avg_battery_used_percent}%`,
                `${data.battery.executions_with_battery_data} execution(s) · ${data.distance.total_distance_km} km total`],
            ].map(([title, value, sub]) => (
              <div key={title} className="rounded-2xl border border-slate-800 bg-slate2 p-5">
                <p className="text-xs font-bold uppercase tracking-wide text-slate-400">{title}</p>
                <p className="mt-2 text-3xl font-extrabold">{value}</p>
                <p className="mt-1 text-xs text-slate-500">{sub}</p>
              </div>
            ))}
          </div>

          <div className="mt-4 grid gap-4 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="font-extrabold">Missions by status</h3>
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={statusData}>
                  <CartesianGrid stroke="#1e293b" />
                  <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} interval={0} angle={-25} textAnchor="end" height={55} />
                  <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
                  <Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="font-extrabold">Missions by category</h3>
              {categoryData.length === 0
                ? <p className="mt-4 text-sm text-slate-400">No missions match these filters.</p>
                : (
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={categoryData}>
                      <CartesianGrid stroke="#1e293b" />
                      <XAxis dataKey="name" tick={{ fill: '#94a3b8', fontSize: 11 }} interval={0} angle={-25} textAnchor="end" height={55} />
                      <YAxis allowDecimals={false} tick={{ fill: '#94a3b8', fontSize: 11 }} />
                      <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                      <Bar dataKey="completed" fill="#34d399" radius={[6, 6, 0, 0]} />
                      <Bar dataKey="failed" fill="#f87171" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>)}
            </div>
            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="font-extrabold">Fleet status</h3>
              {fleetData.length === 0
                ? <p className="mt-4 text-sm text-slate-400">No drones recorded.</p>
                : (
                  <ResponsiveContainer width="100%" height={240}>
                    <PieChart>
                      <Pie data={fleetData} dataKey="value" nameKey="name" innerRadius={55} outerRadius={85} paddingAngle={3}>
                        {fleetData.map((entry, i) => <Cell key={entry.name} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                      </Pie>
                      <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155' }} />
                      <Legend wrapperStyle={{ fontSize: 12 }} />
                    </PieChart>
                  </ResponsiveContainer>)}
            </div>
          </div>

          <div className="mt-4 overflow-x-auto rounded-2xl border border-slate-800 bg-slate2 p-5">
            <h3 className="font-extrabold">Per-drone performance</h3>
            <table className="mt-3 w-full text-left text-sm">
              <thead><tr className="text-xs uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">Drone</th><th className="pr-3">Status</th>
                <th className="pr-3">Battery</th><th className="pr-3">Assigned</th>
                <th className="pr-3">Completed</th><th className="pr-3">Executions</th>
                <th className="pr-3">Avg battery used</th><th>Total distance</th>
              </tr></thead>
              <tbody>
                {data.per_drone.map((d) => (
                  <tr key={d.drone_id} className="border-t border-slate-800">
                    <td className="py-2 pr-3 font-bold">{d.code} · {d.name}</td>
                    <td className="pr-3 capitalize">{d.status.replace('_', ' ')}</td>
                    <td className="pr-3">{Math.round(d.battery_percent)}%</td>
                    <td className="pr-3">{d.assigned_missions}</td>
                    <td className="pr-3">{d.completed_missions}</td>
                    <td className="pr-3">{d.executions}</td>
                    <td className="pr-3">{d.avg_battery_used_percent}%</td>
                    <td>{d.total_distance_km} km</td>
                  </tr>))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 rounded-2xl border border-slate-800 bg-slate2 p-5">
            <h3 className="font-extrabold">Maintenance history</h3>
            <p className="mt-1 text-xs text-slate-500">
              {data.maintenance.total_records} record(s) · {data.maintenance.overdue_drones} drone(s) overdue
            </p>
            {data.maintenance.per_drone.length === 0
              ? <p className="mt-3 text-sm text-slate-400">No maintenance records yet — add one from Fleet Management.</p>
              : data.maintenance.per_drone.map((m) => (
                <p key={m.drone_id} className="mt-3 flex flex-wrap justify-between gap-2 text-sm">
                  <span><b>{m.code}</b> · {m.name} — {m.records} record(s), last {new Date(m.last_performed_at).toLocaleDateString()}</span>
                  <span className={m.overdue ? 'font-bold text-red-300' : 'text-slate-400'}>
                    {m.next_due_at ? `Next due ${new Date(m.next_due_at).toLocaleDateString()}${m.overdue ? ' (overdue)' : ''}` : 'No next due date'}
                  </span>
                </p>))}
          </div>
        </>
      )}
    </>
  );
}
