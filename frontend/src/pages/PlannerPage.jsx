import { useCallback, useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { ArrowUp, ArrowDown, Trash2, Plus, Calculator, MapPin, Sparkles, Trophy, Ban } from 'lucide-react';
import { api } from '../services/api.js';
import DeleteAccess from '../components/DeleteAccess.jsx';

const PAKISTAN_CENTER = [30.3753, 69.3451];

export default function PlannerPage({ user }) {
  const canWrite = user.role === 'admin' || user.role === 'planner';
  const [missions, setMissions] = useState([]);
  const [drones, setDrones] = useState([]);
  const [missionId, setMissionId] = useState('');
  const [droneId, setDroneId] = useState('');
  const [waypoints, setWaypoints] = useState([]);
  const [plan, setPlan] = useState(null);
  const [recommendation, setRecommendation] = useState(null);
  const [requiredPayload, setRequiredPayload] = useState('0');
  const [returnToStart, setReturnToStart] = useState(true);
  const [manual, setManual] = useState({ name: '', latitude: '', longitude: '' });
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const mapRef = useRef(null);
  const layerRef = useRef(null);
  const stateRef = useRef({});
  stateRef.current = { missionId, canWrite };

  useEffect(() => {
    api('/api/missions').then((m) => {
      setMissions(m);
      if (m.length) setMissionId(String(m[0].id));
    }).catch((e) => setError(e.message));
    api('/api/drones').then(setDrones).catch(() => {});
  }, []);

  const loadWaypoints = useCallback(async (id) => {
    if (!id) { setWaypoints([]); return; }
    try { setWaypoints(await api(`/api/missions/${id}/waypoints`)); }
    catch (e) { setError(e.message); }
  }, []);

  useEffect(() => { setPlan(null); setRecommendation(null); loadWaypoints(missionId); }, [missionId, loadWaypoints]);

  const addWaypoint = useCallback(async (name, latitude, longitude) => {
    const { missionId: mid } = stateRef.current;
    if (!mid) { setError('Select a mission first.'); return; }
    setError('');
    try {
      await api(`/api/missions/${mid}/waypoints`, {
        method: 'POST',
        body: JSON.stringify({ name, latitude: Number(latitude), longitude: Number(longitude) }),
      });
      setPlan(null); setRecommendation(null);
      loadWaypoints(mid);
    } catch (e) { setError(e.message); }
  }, [loadWaypoints]);

  // Map init
  useEffect(() => {
    if (mapRef.current) return;
    const map = L.map('planner-map').setView(PAKISTAN_CENTER, 6);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    map.on('click', (e) => {
      if (stateRef.current.canWrite) addWaypoint('', e.latlng.lat, e.latlng.lng);
    });
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, [addWaypoint]);

  // Route redraw
  useEffect(() => {
    const layer = layerRef.current;
    if (!layer) return;
    layer.clearLayers();
    const latlngs = waypoints.map((w) => [w.latitude, w.longitude]);
    waypoints.forEach((w, i) => {
      const icon = L.divIcon({
        className: '',
        html: `<div style="background:${i === 0 ? '#22c55e' : '#06b6d4'};color:#04121f;
          font-weight:800;border-radius:9999px;width:28px;height:28px;display:flex;
          align-items:center;justify-content:center;border:2px solid white;
          box-shadow:0 2px 8px rgba(0,0,0,.5)">${i + 1}</div>`,
        iconSize: [28, 28], iconAnchor: [14, 14],
      });
      L.marker([w.latitude, w.longitude], { icon })
        .bindPopup(`<b>${w.sequence}. ${w.name}</b><br/>${w.latitude.toFixed(5)}, ${w.longitude.toFixed(5)}`)
        .addTo(layer);
    });
    if (latlngs.length > 1) {
      const route = returnToStart ? [...latlngs, latlngs[0]] : latlngs;
      L.polyline(route, { color: '#22d3ee', weight: 4, dashArray: '8 6' }).addTo(layer);
      mapRef.current.fitBounds(L.latLngBounds(latlngs).pad(0.25));
    }
  }, [waypoints, returnToStart]);

  async function calculate() {
    setError(''); setNotice('');
    try {
      const result = await api(`/api/missions/${missionId}/plan`, {
        method: 'POST',
        body: JSON.stringify({
          drone_id: droneId ? Number(droneId) : null,
          return_to_start: returnToStart,
        }),
      });
      setPlan(result);
    } catch (e) { setError(e.message); }
  }

  async function recommend() {
    setError(''); setNotice('');
    try {
      const result = await api(`/api/missions/${missionId}/recommendations`, {
        method: 'POST',
        body: JSON.stringify({
          return_to_start: returnToStart,
          required_payload_kg: Number(requiredPayload) || 0,
        }),
      });
      setRecommendation(result);
    } catch (e) { setError(e.message); }
  }

  function useRecommendedDrone(candidate) {
    setDroneId(String(candidate.drone_id));
    setPlan(null);
    setNotice(`${candidate.drone_code} selected — now run Calculate Route & Feasibility, then assign it in Mission Management.`);
  }

  async function move(index, dir) {
    const ids = waypoints.map((w) => w.id);
    const j = index + dir;
    if (j < 0 || j >= ids.length) return;
    [ids[index], ids[j]] = [ids[j], ids[index]];
    try {
      setWaypoints(await api(`/api/missions/${missionId}/waypoints/order`, {
        method: 'PUT', body: JSON.stringify({ ordered_ids: ids }),
      }));
      setPlan(null); setRecommendation(null);
    } catch (e) { setError(e.message); }
  }

  async function remove(wp) {
    await api(`/api/missions/${missionId}/waypoints/${wp.id}`, { method: 'DELETE' });
    setPlan(null); setRecommendation(null); loadWaypoints(missionId);
  }

  const mission = missions.find((m) => String(m.id) === String(missionId));
  const inputCls = 'w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 text-sm outline-none focus:border-cyan-400';

  return (
    <div>
      <h2 className="text-2xl font-extrabold">Intelligent Mission Planner</h2>
      <p className="mt-1 text-sm text-slate-400">
        Select a mission and click the map to add waypoints — the system then recommends the best drone, with a reason for every acceptance and rejection.
      </p>

      <div className="mt-5 grid gap-3 md:grid-cols-3">
        <label className="text-xs font-semibold text-slate-300">Mission
          <select value={missionId} onChange={(e) => setMissionId(e.target.value)} className={`${inputCls} mt-1`}>
            {missions.length === 0 && <option value="">No missions — create one first</option>}
            {missions.map((m) => <option key={m.id} value={m.id}>{m.title} ({m.status})</option>)}
          </select>
        </label>
        <label className="text-xs font-semibold text-slate-300">Drone (for battery check)
          <select value={droneId} onChange={(e) => setDroneId(e.target.value)} className={`${inputCls} mt-1`}>
            <option value="">Assigned drone / none</option>
            {drones.map((d) => (
              <option key={d.id} value={d.id}>
                {d.code} · {d.name} — battery {d.battery_percent}% · {d.status.replace('_', ' ')}
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-end gap-2 pb-2 text-sm text-slate-300">
          <input type="checkbox" checked={returnToStart}
            onChange={(e) => { setReturnToStart(e.target.checked); setPlan(null); setRecommendation(null); }}
            className="h-4 w-4 accent-cyan-400" />
          Return to start (round trip)
        </label>
      </div>

      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</p>}
      {notice && <p className="mt-4 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-300">{notice}</p>}

      <div className="mt-5 grid gap-5 xl:grid-cols-[1fr_380px]">
        <div id="planner-map" className="h-[380px] sm:h-[560px] overflow-hidden rounded-3xl border border-slate-800" />

        <div className="space-y-4">
          <section className="rounded-3xl border border-slate-800 bg-slate2 p-5">
            <h3 className="flex items-center gap-2 font-extrabold"><MapPin size={17} /> Waypoints ({waypoints.length})</h3>
            {waypoints.length === 0
              ? <p className="mt-3 text-sm text-slate-400">Click the map to add waypoints — the first point is the start/base, the rest are route points.</p>
              : (
                <ol className="mt-3 space-y-2">
                  {waypoints.map((w, i) => (
                    <li key={w.id} className="flex items-center gap-2 rounded-xl border border-slate-800 bg-panel px-3 py-2 text-sm">
                      <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-extrabold text-slate-950 ${i === 0 ? 'bg-emerald-400' : 'bg-cyan-400'}`}>{i + 1}</span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate font-semibold">{w.name}</span>
                        <span className="block text-[11px] text-slate-500">{w.latitude.toFixed(5)}, {w.longitude.toFixed(5)}</span>
                      </span>
                      {canWrite && (
                        <>
                          <button onClick={() => move(i, -1)} className="rounded p-1 hover:bg-slate-700" title="Move up"><ArrowUp size={14} /></button>
                          <button onClick={() => move(i, 1)} className="rounded p-1 hover:bg-slate-700" title="Move down"><ArrowDown size={14} /></button>
                        </>
                      )}
                      <DeleteAccess user={user} resourceType="waypoint" resourceId={w.id}
                        iconOnly label="Delete waypoint"
                        confirmText={`Delete waypoint "${w.name}"?`}
                        onDelete={() => remove(w)}
                        onNotice={setNotice} onError={setError}
                        className="flex items-center gap-1 rounded p-1 hover:bg-slate-700 hover:text-red-300 disabled:opacity-50" />
                    </li>
                  ))}
                </ol>
              )}
            {canWrite && (
              <form className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-3" onSubmit={(e) => {
                e.preventDefault();
                addWaypoint(manual.name, manual.latitude, manual.longitude);
                setManual({ name: '', latitude: '', longitude: '' });
              }}>
                <input value={manual.name} onChange={(e) => setManual({ ...manual, name: e.target.value })}
                  placeholder="Name" className={inputCls} />
                <input value={manual.latitude} onChange={(e) => setManual({ ...manual, latitude: e.target.value })}
                  placeholder="Latitude" type="number" step="any" min="-90" max="90" required className={inputCls} />
                <input value={manual.longitude} onChange={(e) => setManual({ ...manual, longitude: e.target.value })}
                  placeholder="Longitude" type="number" step="any" min="-180" max="180" required className={inputCls} />
                <button className="col-span-3 flex items-center justify-center gap-2 rounded-xl border border-cyan-500/50 py-2 text-sm font-bold text-cyan-300 hover:bg-cyan-500/10">
                  <Plus size={15} /> Add waypoint manually
                </button>
              </form>
            )}
          </section>

          <button onClick={calculate} disabled={!missionId}
            className="flex w-full items-center justify-center gap-2 rounded-2xl bg-cyan-400 py-3.5 font-extrabold text-slate-950 disabled:opacity-40">
            <Calculator size={18} /> Calculate Route &amp; Feasibility
          </button>

          {plan && (
            <section className={`rounded-3xl border p-5 ${plan.feasible
              ? 'border-emerald-500/50 bg-emerald-500/10' : 'border-red-500/50 bg-red-500/10'}`}>
              <h3 className={`text-xl font-extrabold ${plan.feasible ? 'text-emerald-300' : 'text-red-300'}`}>
                {plan.feasible ? '✅ GO — Mission Feasible' : '⛔ NO-GO — Not Feasible'}
              </h3>
              <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div><dt className="text-slate-400">Distance</dt><dd className="font-bold">{plan.distance_km} km</dd></div>
                <div><dt className="text-slate-400">Duration</dt><dd className="font-bold">{plan.duration_minutes} min</dd></div>
                {plan.drone_code && (
                  <>
                    <div><dt className="text-slate-400">Drone</dt><dd className="font-bold">{plan.drone_code} ({plan.battery_percent}%)</dd></div>
                    <div><dt className="text-slate-400">Battery needed</dt><dd className="font-bold">{plan.battery_required_percent}%</dd></div>
                    <div><dt className="text-slate-400">Reserve</dt><dd className="font-bold">{plan.battery_reserve_percent}%</dd></div>
                    <div><dt className="text-slate-400">Remaining</dt><dd className="font-bold">{plan.remaining_battery_percent}%</dd></div>
                  </>
                )}
              </dl>
              <p className="mt-3 text-sm text-slate-200">{plan.explanation}</p>
              {plan.warnings?.length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-amber-200">
                  {plan.warnings.map((w) => <li key={w}>⚠ {w}</li>)}
                </ul>
              )}
              {plan.reasons.length > 0 && (
                <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-red-200">
                  {plan.reasons.map((r) => <li key={r}>{r}</li>)}
                </ul>
              )}
              {mission && (
                <p className="mt-3 text-xs text-slate-400">
                  Assumptions: speed {mission.speed_kmh} km/h, altitude {mission.altitude_m} m,
                  endurance scaled by battery health. Simulation only.
                </p>
              )}
            </section>
          )}

          <section className="rounded-3xl border border-cyan-500/30 bg-slate2 p-5">
            <h3 className="flex items-center gap-2 font-extrabold"><Sparkles size={17} className="text-cyan-300" /> Best Drone Recommendation</h3>
            <p className="mt-1 text-xs leading-5 text-slate-400">
              Rule-based scoring (55% battery margin · 20% battery health · 25% endurance headroom).
              Busy, maintenance, low-battery, or booked drones are rejected with a stated reason.
            </p>
            <label className="mt-3 block text-xs font-semibold text-slate-300">Required payload (kg, 0 = none)
              <input value={requiredPayload} onChange={(e) => setRequiredPayload(e.target.value)}
                type="number" min="0" step="0.5" className={`${inputCls} mt-1`} />
            </label>
            <button onClick={recommend} disabled={!missionId}
              className="mt-3 flex w-full items-center justify-center gap-2 rounded-2xl border border-cyan-400/60 py-3 font-extrabold text-cyan-300 hover:bg-cyan-400/10 disabled:opacity-40">
              <Sparkles size={17} /> Recommend Best Drone
            </button>

            {recommendation && (
              <div className="mt-4">
                <p className={`rounded-xl border px-3 py-2 text-sm font-semibold ${recommendation.best_drone_code
                  ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-200'
                  : 'border-red-500/40 bg-red-500/10 text-red-200'}`}>
                  {recommendation.summary}
                </p>
                <p className="mt-2 text-xs text-slate-400">
                  Route {recommendation.distance_km} km · {recommendation.duration_minutes} min ·
                  reserve {recommendation.battery_reserve_percent}%
                  {recommendation.required_payload_kg > 0 && ` · payload ${recommendation.required_payload_kg} kg`}
                </p>
                <ol className="mt-3 space-y-2">
                  {recommendation.candidates.map((c) => (
                    <li key={c.drone_id} className={`rounded-2xl border p-3 text-sm ${c.eligible
                      ? (c.rank === 1 ? 'border-emerald-500/50 bg-emerald-500/10' : 'border-slate-700 bg-panel')
                      : 'border-slate-800 bg-panel opacity-80'}`}>
                      <div className="flex items-center justify-between gap-2">
                        <span className="flex items-center gap-2 font-extrabold">
                          {c.eligible
                            ? (c.rank === 1 ? <Trophy size={15} className="text-amber-300" /> : <span className="text-cyan-300">#{c.rank}</span>)
                            : <Ban size={15} className="text-red-300" />}
                          {c.drone_code} · {c.drone_name}
                        </span>
                        {c.eligible
                          ? <span className="rounded-full bg-cyan-400 px-2 py-0.5 text-xs font-extrabold text-slate-950">{c.score}/100</span>
                          : <span className="rounded-full border border-red-500/40 px-2 py-0.5 text-xs font-bold text-red-300">Rejected</span>}
                      </div>
                      <p className="mt-1 text-xs text-slate-400">
                        {c.status.replace('_', ' ')} · battery {c.battery_percent}% (health {c.battery_health}%) ·
                        needs {c.battery_required_percent}% · remaining {c.remaining_battery_percent}% ·
                        payload {c.payload_capacity_kg} kg
                      </p>
                      {c.eligible && c.score_components && (
                        <p className="mt-1 text-xs text-slate-500">
                          Margin {c.score_components.battery_margin} · Health {c.score_components.battery_health} ·
                          Endurance headroom {c.score_components.endurance_headroom}
                        </p>
                      )}
                      {c.strengths.length > 0 && (
                        <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs text-emerald-200">
                          {c.strengths.map((t) => <li key={t}>{t}</li>)}
                        </ul>
                      )}
                      {c.warnings.length > 0 && (
                        <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs text-amber-200">
                          {c.warnings.map((t) => <li key={t}>⚠ {t}</li>)}
                        </ul>
                      )}
                      {c.reasons.length > 0 && (
                        <ul className="mt-1 list-disc space-y-0.5 pl-5 text-xs text-red-200">
                          {c.reasons.map((t) => <li key={t}>{t}</li>)}
                        </ul>
                      )}
                      {c.eligible && (
                        <button onClick={() => useRecommendedDrone(c)}
                          className="mt-2 rounded-lg border border-cyan-500/50 px-3 py-1.5 text-xs font-bold text-cyan-300 hover:bg-cyan-500/10">
                          Use {c.drone_code} for feasibility check
                        </button>
                      )}
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
