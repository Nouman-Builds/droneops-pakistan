import { useEffect, useState } from 'react';
import { Plane, CheckCircle2, XCircle, BatteryWarning, Wrench, Gauge, FlaskConical } from 'lucide-react';
import { api } from '../services/api.js';

const statusStyle = {
  available: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  in_mission: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
  maintenance: 'border-amber-500/40 bg-amber-500/10 text-amber-300',
  inactive: 'border-slate-600 bg-slate-700/30 text-slate-400',
  completed: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300',
  failed: 'border-red-500/40 bg-red-500/10 text-red-300',
  running: 'border-cyan-500/40 bg-cyan-500/10 text-cyan-300',
  scheduled: 'border-blue-500/40 bg-blue-500/10 text-blue-300',
};

function Kpi({ icon: Icon, label, value, sub }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
      <div className="flex items-center gap-2 text-slate-400">
        <Icon size={16} className="text-cyan-300" />
        <span className="text-xs font-bold uppercase tracking-wide">{label}</span>
      </div>
      <p className="mt-2 text-3xl font-extrabold">{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-500">{sub}</p>}
    </div>
  );
}

export default function DashboardPage({ user, apiStatus }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api('/api/analytics/dashboard').then(setData).catch((e) => setError(e.message));
  }, []);

  const fleet = data?.fleet;
  const missions = data?.missions;
  const alerts = data?.alerts;

  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="text-2xl font-extrabold">Command Dashboard</h2>
        <span className="ml-auto rounded-full border border-cyan-500/40 bg-cyan-500/10 px-3 py-1 text-xs font-bold text-cyan-300">{apiStatus}</span>
      </div>
      <p className="mt-2 max-w-3xl text-sm text-slate-400">
        Signed in as {user.name} ({user.role}). All modules live: every number below is
        computed live from the database — add a drone or finish a mission and this
        page changes. Analytics/PDF are in Analytics; test cases, defects and quality metrics are in the Quality Center.
      </p>
      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
      {!data && !error && <p className="mt-6 text-slate-400">Loading live figures…</p>}
      {data && (
        <>
          <div className="mt-6 grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            <Kpi icon={Plane} label="Drones" value={fleet.total_drones}
              sub={`${fleet.available} available · ${fleet.in_mission} in mission · ${fleet.maintenance} maintenance · ${fleet.inactive} inactive`} />
            <Kpi icon={Gauge} label="Fleet utilization" value={`${data.fleet_utilization_percent}%`}
              sub="In-mission share of active drones" />
            <Kpi icon={CheckCircle2} label="Missions completed" value={missions.completed}
              sub={`${missions.total_missions} total · ${missions.completion_percent}% of finished`} />
            <Kpi icon={XCircle} label="Missions failed" value={missions.failed}
              sub={`${missions.failure_percent}% of finished missions`} />
          </div>

          <div className="mt-4 grid gap-4 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="flex items-center gap-2 font-extrabold">
                <BatteryWarning size={17} className="text-amber-300" /> Low-battery alerts
              </h3>
              <p className="mt-1 text-xs text-slate-500">Active drones below {alerts.low_battery_threshold_percent}% battery</p>
              {alerts.low_battery.length === 0
                ? <p className="mt-3 text-sm text-emerald-300">No low-battery drones.</p>
                : alerts.low_battery.map((a) => (
                  <p key={a.drone_id} className="mt-3 flex items-center justify-between text-sm">
                    <span><b>{a.code}</b> · {a.name}</span>
                    <span className="font-extrabold text-red-300">{Math.round(a.battery_percent)}%</span>
                  </p>))}
              <h3 className="mt-5 flex items-center gap-2 font-extrabold">
                <Wrench size={17} className="text-amber-300" /> Maintenance alerts
              </h3>
              {alerts.maintenance.length === 0
                ? <p className="mt-3 text-sm text-emerald-300">No maintenance alerts.</p>
                : alerts.maintenance.map((a, i) => (
                  <p key={i} className="mt-3 text-sm"><b>{a.code}</b> · {a.name}
                    <span className="block text-xs text-slate-500">{a.reason}</span></p>))}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="font-extrabold">Missions by status</h3>
              <div className="mt-3 space-y-2">
                {Object.entries(missions.missions_by_status).map(([status, count]) => (
                  <p key={status} className="flex items-center justify-between text-sm">
                    <span className={`rounded-full border px-2.5 py-0.5 text-xs font-bold capitalize ${statusStyle[status] || 'border-slate-700 text-slate-300'}`}>
                      {status.replace('_', ' ')}
                    </span>
                    <b>{count}</b>
                  </p>))}
              </div>
              <p className="mt-4 flex items-center gap-2 text-xs text-slate-500">
                <FlaskConical size={14} className="text-cyan-300" />
                {data.scenarios.total_scenarios} scenario(s), {data.scenarios.total_analysis_runs} analysis run(s) recorded
              </p>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate2 p-5">
              <h3 className="font-extrabold">Recent missions</h3>
              {data.recent_missions.length === 0
                ? <p className="mt-3 text-sm text-slate-400">No missions yet — create one in Mission Management.</p>
                : data.recent_missions.map((m) => (
                  <div key={m.id} className="mt-3 border-b border-slate-800 pb-3 last:border-0">
                    <p className="text-sm font-bold">{m.title}</p>
                    <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
                      <span className={`rounded-full border px-2 py-0.5 font-bold capitalize ${statusStyle[m.status] || 'border-slate-700 text-slate-300'}`}>{m.status}</span>
                      <span className="capitalize">{m.category.replaceAll('_', ' ')}</span>
                      {m.drone_code && <span>· {m.drone_code}</span>}
                      <span>· {m.created_at ? new Date(m.created_at).toLocaleDateString() : ''}</span>
                    </p>
                  </div>))}
            </div>
          </div>
        </>
      )}
    </>
  );
}
