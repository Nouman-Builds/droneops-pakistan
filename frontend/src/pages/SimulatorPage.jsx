import { useCallback, useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import { Play, Pause, Square, Gauge, Battery, Navigation, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api.js';

const PAKISTAN_CENTER = [30.3753, 69.3451];

function haversineKm(lat1, lon1, lat2, lon2) {
  const r = 6371;
  const p1 = (lat1 * Math.PI) / 180;
  const p2 = (lat2 * Math.PI) / 180;
  const dphi = ((lat2 - lat1) * Math.PI) / 180;
  const dlmb = ((lon2 - lon1) * Math.PI) / 180;
  const a = Math.sin(dphi / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dlmb / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(a));
}

export default function SimulatorPage({ user }) {
  const canOperate = user?.role === 'admin' || user?.role === 'operator';
  const [missions, setMissions] = useState([]);
  const [missionId, setMissionId] = useState('');
  const [waypoints, setWaypoints] = useState([]);
  const [returnToStart, setReturnToStart] = useState(true);
  const [speedMultiplier, setSpeedMultiplier] = useState(20);
  const [sim, setSim] = useState(null);
  const [phase, setPhase] = useState('idle');
  const [progress, setProgress] = useState(0);
  const [battery, setBattery] = useState(null);
  const [currentWaypoint, setCurrentWaypoint] = useState(0);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const mapRef = useRef(null);
  const layerRef = useRef(null);
  const droneMarkerRef = useRef(null);
  const animRef = useRef({ raf: null, lastTs: null, elapsedSimSec: 0, lastReport: 0 });
  const stateRef = useRef({});
  stateRef.current = { phase, speedMultiplier, missionId };

  const mission = missions.find((m) => String(m.id) === String(missionId));
  const scheduled = missions.filter((m) => m.status === 'scheduled');

  const loadMissions = useCallback(async () => {
    try {
      const m = await api('/api/missions');
      setMissions(m);
      return m;
    } catch (e) { setError(e.message); return []; }
  }, []);

  useEffect(() => {
    loadMissions().then((m) => {
      const first = m.find((x) => x.status === 'scheduled' && x.waypoint_count >= 2)
        || m.find((x) => x.status === 'scheduled');
      if (first) setMissionId(String(first.id));
    });
  }, [loadMissions]);

  useEffect(() => {
    if (!missionId) { setWaypoints([]); return; }
    api(`/api/missions/${missionId}/waypoints`).then(setWaypoints).catch((e) => setError(e.message));
    api(`/api/missions/${missionId}/simulation`).then((s) => {
      if (s && (s.result === 'running' || s.result === 'paused')) {
        setSim(s); setPhase(s.result); setProgress(s.progress_percent);
        setBattery(s.battery_remaining_percent);
        animRef.current.elapsedSimSec = (s.progress_percent / 100) * (s.duration_minutes || 0) * 60;
      } else { setSim(s); setPhase('idle'); setProgress(0); }
    }).catch(() => {});
  }, [missionId]);

  // Map init
  useEffect(() => {
    if (mapRef.current) return;
    const map = L.map('simulator-map').setView(PAKISTAN_CENTER, 6);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);
    mapRef.current = map;
    return () => { map.remove(); mapRef.current = null; };
  }, []);

  const routePoints = waypoints.length > 1
    ? (returnToStart ? [...waypoints, waypoints[0]] : waypoints)
    : waypoints;

  // Route draw
  useEffect(() => {
    const layer = layerRef.current;
    if (!layer) return;
    layer.clearLayers();
    droneMarkerRef.current = null;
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
        .bindPopup(`<b>${w.sequence}. ${w.name}</b>`)
        .addTo(layer);
    });
    if (latlngs.length > 1) {
      const route = returnToStart ? [...latlngs, latlngs[0]] : latlngs;
      L.polyline(route, { color: '#22d3ee', weight: 4, dashArray: '8 6' }).addTo(layer);
      mapRef.current.fitBounds(L.latLngBounds(latlngs).pad(0.25));
      const droneIcon = L.divIcon({
        className: '',
        html: `<div style="font-size:30px;line-height:1;filter:drop-shadow(0 2px 6px rgba(0,0,0,.7))">🚁</div>`,
        iconSize: [36, 36], iconAnchor: [18, 18],
      });
      droneMarkerRef.current = L.marker(latlngs[0], { icon: droneIcon, zIndexOffset: 1000 }).addTo(layer);
    }
  }, [waypoints, returnToStart]);

  function positionAt(progressPercent) {
    // Route interpolation
    const pts = routePoints;
    if (pts.length < 2) return null;
    const legs = [];
    let total = 0;
    for (let i = 0; i < pts.length - 1; i += 1) {
      const km = haversineKm(pts[i].latitude, pts[i].longitude,
        pts[i + 1].latitude, pts[i + 1].longitude);
      legs.push(km); total += km;
    }
    let target = (progressPercent / 100) * total;
    for (let i = 0; i < legs.length; i += 1) {
      if (target <= legs[i] || i === legs.length - 1) {
        const f = legs[i] === 0 ? 0 : Math.min(1, target / legs[i]);
        return {
          lat: pts[i].latitude + (pts[i + 1].latitude - pts[i].latitude) * f,
          lng: pts[i].longitude + (pts[i + 1].longitude - pts[i].longitude) * f,
          waypointIndex: Math.min(i + 1, waypoints.length - 1),
        };
      }
      target -= legs[i];
    }
    return null;
  }

  const stopAnimation = useCallback(() => {
    if (animRef.current.raf) cancelAnimationFrame(animRef.current.raf);
    animRef.current.raf = null;
    animRef.current.lastTs = null;
  }, []);

  useEffect(() => stopAnimation, [stopAnimation]);

  async function finishSimulation(finalBattery) {
    stopAnimation();
    try {
      const done = await api(`/api/missions/${missionId}/simulation/complete`, {
        method: 'POST',
        body: JSON.stringify({ battery_remaining_percent: finalBattery }),
      });
      setSim(done); setPhase('completed'); setProgress(100);
      setNotice(`Simulation complete — mission Completed, ${done.drone_code} is available again with ${Math.round(finalBattery)}% battery.`);
      loadMissions();
    } catch (e) { setError(e.message); setPhase('idle'); }
  }

  function animate(simState) {
    const totalSimSec = (simState.duration_minutes || 1) * 60;
    const startBattery = simState.battery_start_percent ?? 100;
    const plannedRemaining = simState.battery_remaining_percent;
    const tick = (ts) => {
      const anim = animRef.current;
      if (stateRef.current.phase !== 'running') return;
      if (anim.lastTs == null) anim.lastTs = ts;
      const dtReal = (ts - anim.lastTs) / 1000;
      anim.lastTs = ts;
      anim.elapsedSimSec += dtReal * stateRef.current.speedMultiplier;
      const pct = Math.min(100, (anim.elapsedSimSec / totalSimSec) * 100);
      // Battery drain
      const totalDrain = startBattery - (plannedRemaining ?? startBattery);
      const batt = startBattery - (pct / 100) * Math.max(0, totalDrain);
      setProgress(pct);
      setBattery(batt);
      const pos = positionAt(pct);
      if (pos) {
        setCurrentWaypoint(pos.waypointIndex);
        droneMarkerRef.current?.setLatLng([pos.lat, pos.lng]);
      }
      if (ts - anim.lastReport > 2000 && pct < 100) {
        anim.lastReport = ts;
        api(`/api/missions/${stateRef.current.missionId}/simulation/progress`, {
          method: 'POST',
          body: JSON.stringify({
            progress_percent: pct,
            current_waypoint_index: pos ? pos.waypointIndex : 0,
            battery_remaining_percent: batt,
          }),
        }).catch(() => {});
      }
      if (pct >= 100) { finishSimulation(batt); return; }
      anim.raf = requestAnimationFrame(tick);
    };
    animRef.current.lastTs = null;
    animRef.current.raf = requestAnimationFrame(tick);
  }

  async function startWithPlan() {
    // Start execution
    setError(''); setNotice('');
    try {
      const plan = await api(`/api/missions/${missionId}/plan`, {
        method: 'POST',
        body: JSON.stringify({ drone_id: null, return_to_start: returnToStart }),
      });
      const s = await api(`/api/missions/${missionId}/simulation/start`, {
        method: 'POST',
        body: JSON.stringify({ return_to_start: returnToStart }),
      });
      setSim(s); setPhase('running'); setProgress(0);
      setBattery(s.battery_start_percent);
      animRef.current.elapsedSimSec = 0;
      stateRef.current.phase = 'running';
      animate({ ...s, battery_remaining_percent: plan.remaining_battery_percent });
      loadMissions();
    } catch (e) { setError(e.message); }
  }

  async function pause() {
    try {
      const s = await api(`/api/missions/${missionId}/simulation/pause`, { method: 'POST' });
      setSim(s); setPhase('paused'); stateRef.current.phase = 'paused'; stopAnimation();
    } catch (e) { setError(e.message); }
  }

  async function resume() {
    try {
      const s = await api(`/api/missions/${missionId}/simulation/resume`, { method: 'POST' });
      setSim(s); setPhase('running'); stateRef.current.phase = 'running';
      const plan = await api(`/api/missions/${missionId}/plan`, {
        method: 'POST',
        body: JSON.stringify({ drone_id: s.drone_id, return_to_start: returnToStart }),
      }).catch(() => null);
      animate({
        ...s,
        battery_start_percent: s.battery_start_percent,
        battery_remaining_percent: plan ? plan.remaining_battery_percent : s.battery_remaining_percent,
      });
    } catch (e) { setError(e.message); }
  }

  async function abort() {
    if (!window.confirm('Stop the simulation? The mission will be marked Failed.')) return;
    stopAnimation();
    try {
      const s = await api(`/api/missions/${missionId}/simulation/abort`, {
        method: 'POST',
        body: JSON.stringify({
          battery_remaining_percent: battery,
          reason: 'Operator stopped the simulation',
        }),
      });
      setSim(s); setPhase('aborted');
      setNotice(`Simulation stopped — mission marked Failed, ${s.drone_code} is available again. Duplicate the mission to retry.`);
      loadMissions();
    } catch (e) { setError(e.message); }
  }

  const inputCls = 'w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 text-sm outline-none focus:border-cyan-400';
  const canStart = canOperate && mission && mission.status === 'scheduled' && waypoints.length >= 2
    && (phase === 'idle' || phase === 'completed' || phase === 'aborted');

  return (
    <div>
      <h2 className="text-2xl font-extrabold">Flight Simulator</h2>
      <p className="mt-1 text-sm text-slate-400">
        Pick a Scheduled mission, press Start, and watch the drone fly the route.
        The mission completes only when the simulated route actually finishes — simulation only, no real drone is controlled.
      </p>
      {!canOperate && (
        <p className="mt-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
          Planner is read-only here — operating the simulator is Operator/Admin only.
        </p>
      )}

      <div className="mt-5 grid gap-3 md:grid-cols-3">
        <label className="text-xs font-semibold text-slate-300">Scheduled mission
          <select value={missionId} disabled={phase === 'running' || phase === 'paused'}
            onChange={(e) => { setMissionId(e.target.value); setPhase('idle'); setProgress(0); setNotice(''); }}
            className={`${inputCls} mt-1`}>
            {scheduled.length === 0 && <option value="">No scheduled missions</option>}
            {missions.filter((m) => m.status === 'scheduled' || String(m.id) === String(missionId))
              .map((m) => (
                <option key={m.id} value={m.id}>
                  {m.title} ({m.status}) · {m.waypoint_count} waypoints{m.drone_code ? ` · ${m.drone_code}` : ''}
                </option>
              ))}
          </select>
        </label>
        <label className="text-xs font-semibold text-slate-300">Simulation speed
          <select value={speedMultiplier} onChange={(e) => setSpeedMultiplier(Number(e.target.value))}
            className={`${inputCls} mt-1`}>
            <option value={1}>1x (real time)</option>
            <option value={5}>5x</option>
            <option value={20}>20x (demo)</option>
            <option value={60}>60x (fast demo)</option>
          </select>
        </label>
        <label className="flex items-end gap-2 pb-2 text-sm text-slate-300">
          <input type="checkbox" checked={returnToStart} disabled={phase === 'running' || phase === 'paused'}
            onChange={(e) => setReturnToStart(e.target.checked)}
            className="h-4 w-4 accent-cyan-400" />
          Return to start (round trip)
        </label>
      </div>

      {scheduled.length === 0 && phase === 'idle' && (
        <p className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
          No scheduled mission yet. In Mission Management: Validate the mission, assign an
          available drone, set scheduled start/end times (Edit), then press Schedule —
          it will appear here.
        </p>
      )}
      {mission && mission.status === 'scheduled' && waypoints.length < 2 && (
        <p className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
          This mission has {waypoints.length} waypoint(s). Add at least 2 in the Mission Planner first.
        </p>
      )}
      {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-sm text-red-300">{error}</p>}
      {notice && (
        <p className="mt-4 flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm font-semibold text-emerald-200">
          <CheckCircle2 size={17} /> {notice}
        </p>
      )}

      <div className="mt-5 grid gap-5 xl:grid-cols-[1fr_380px]">
        <div id="simulator-map" className="h-[380px] sm:h-[560px] overflow-hidden rounded-3xl border border-slate-800" />

        <div className="space-y-4">
          <section className="rounded-3xl border border-slate-800 bg-slate2 p-5">
            <h3 className="flex items-center gap-2 font-extrabold"><Navigation size={17} className="text-cyan-300" /> Simulation control</h3>
            <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-3">
              <button onClick={startWithPlan} disabled={!canStart}
                className="flex items-center justify-center gap-1.5 rounded-xl bg-cyan-400 py-2.5 text-sm font-extrabold text-slate-950 disabled:opacity-40">
                <Play size={15} /> Start
              </button>
              {phase === 'paused' ? (
                <button onClick={resume} disabled={!canOperate}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-cyan-400/60 py-2.5 text-sm font-extrabold text-cyan-300">
                  <Play size={15} /> Resume
                </button>
              ) : (
                <button onClick={pause} disabled={!canOperate || phase !== 'running'}
                  className="flex items-center justify-center gap-1.5 rounded-xl border border-slate-600 py-2.5 text-sm font-extrabold text-slate-200 disabled:opacity-40">
                  <Pause size={15} /> Pause
                </button>
              )}
              <button onClick={abort} disabled={!canOperate || (phase !== 'running' && phase !== 'paused')}
                className="flex items-center justify-center gap-1.5 rounded-xl border border-red-500/50 py-2.5 text-sm font-extrabold text-red-300 disabled:opacity-40">
                <Square size={15} /> Stop
              </button>
            </div>

            <div className="mt-5">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-300">
                <span>Progress</span><span>{progress.toFixed(1)}%</span>
              </div>
              <div className="mt-1 h-3 overflow-hidden rounded-full bg-panel">
                <div className="h-full rounded-full bg-cyan-400 transition-[width] duration-150"
                  style={{ width: `${progress}%` }} />
              </div>
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="flex items-center gap-1 text-slate-400"><Battery size={14} /> Battery</dt>
                <dd className="font-bold">{battery == null ? '—' : `${battery.toFixed(1)}%`}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Waypoint</dt>
                <dd className="font-bold">
                  {waypoints.length ? `${Math.min(currentWaypoint + 1, waypoints.length)} / ${waypoints.length}` : '—'}
                  {waypoints[currentWaypoint] ? ` · ${waypoints[currentWaypoint].name}` : ''}
                </dd>
              </div>
              <div>
                <dt className="flex items-center gap-1 text-slate-400"><Gauge size={14} /> Speed</dt>
                <dd className="font-bold">{mission ? `${mission.speed_kmh} km/h × ${speedMultiplier}` : '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Altitude</dt>
                <dd className="font-bold">{mission ? `${mission.altitude_m} m` : '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Drone</dt>
                <dd className="font-bold">{sim?.drone_code || mission?.drone_code || '—'}</dd>
              </div>
              <div>
                <dt className="text-slate-400">Status</dt>
                <dd className="font-bold capitalize">{phase === 'idle' ? (mission?.status || '—') : phase}</dd>
              </div>
            </dl>
            {sim?.explanation && phase !== 'idle' && (
              <p className="mt-3 text-xs leading-5 text-slate-400">{sim.explanation}</p>
            )}
          </section>

          <section className="rounded-3xl border border-slate-800 bg-slate2 p-5">
            <h3 className="font-extrabold">Route</h3>
            {waypoints.length === 0
              ? <p className="mt-2 text-sm text-slate-400">No waypoints on this mission yet.</p>
              : (
                <ol className="mt-3 space-y-2">
                  {waypoints.map((w, i) => (
                    <li key={w.id} className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-sm ${
                      i === currentWaypoint && (phase === 'running' || phase === 'paused')
                        ? 'border-cyan-400/60 bg-cyan-400/10' : 'border-slate-800 bg-panel'}`}>
                      <span className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-extrabold text-slate-950 ${i === 0 ? 'bg-emerald-400' : 'bg-cyan-400'}`}>{i + 1}</span>
                      <span className="min-w-0 flex-1 truncate font-semibold">{w.name}</span>
                      <span className="text-[11px] text-slate-500">{w.latitude.toFixed(4)}, {w.longitude.toFixed(4)}</span>
                    </li>
                  ))}
                </ol>
              )}
          </section>
        </div>
      </div>
    </div>
  );
}
