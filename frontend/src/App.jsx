import { useEffect, useRef, useState } from 'react';
import { LayoutDashboard, Plane, Map, FlaskConical, ShieldCheck, BarChart3, LogOut, Rocket, Menu, X } from 'lucide-react';
import { apiUrl, fetchMe, getToken, login, setToken } from './services/api.js';
import FleetPage from './pages/FleetPage.jsx';
import MissionsPage from './pages/MissionsPage.jsx';
import PlannerPage from './pages/PlannerPage.jsx';
import ScenarioLabPage from './pages/ScenarioLabPage.jsx';
import SimulatorPage from './pages/SimulatorPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import AnalyticsPage from './pages/AnalyticsPage.jsx';
import QualityCenterPage from './pages/QualityCenterPage.jsx';

const NAV = [
  ['Command Dashboard', LayoutDashboard],
  ['Fleet Management', Plane],
  ['Mission Management', Plane],
  ['Mission Planner', Map],
  ['Scenario Lab', FlaskConical],
  ['Simulator', Rocket],
  ['Analytics', BarChart3],
  ['Quality Center', ShieldCheck],
];

export default function App() {
  const [apiStatus, setApiStatus] = useState('checking…');
  const [user, setUser] = useState(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [page, setPage] = useState('Command Dashboard');
  const [menuOpen, setMenuOpen] = useState(false);
  const [idleWarn, setIdleWarn] = useState(0);
  const [notice, setNotice] = useState('');
  const lastActivity = useRef(Date.now());

  useEffect(() => {
    fetch(apiUrl('/api/health'))
      .then((r) => r.json())
      .then((d) => setApiStatus(d.status === 'ok' ? 'API connected' : 'API error'))
      .catch(() => setApiStatus('API offline — start the backend'));
    if (getToken()) fetchMe().then(setUser).catch(() => setToken(null));
  }, []);

  async function onLogin(e) {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const data = await login(email, password);
      setToken(data.access_token);
      lastActivity.current = Date.now();
      setIdleWarn(0);
      setNotice('');
      setUser(data.user);
    } catch (err) {
      setError(err.message);
    } finally { setBusy(false); }
  }
  function signOut(message = '') {
    setToken(null);
    setUser(null);
    setIdleWarn(0);
    setPassword('');
    if (message) setNotice(message);
  }
  function onLogout() { signOut(); }

  // Idle timeout
  useEffect(() => {
    if (!user) return undefined;
    lastActivity.current = Date.now();
    const bump = () => { lastActivity.current = Date.now(); setIdleWarn(0); };
    const events = ['pointerdown', 'keydown', 'scroll', 'touchstart'];
    events.forEach((e) => window.addEventListener(e, bump, { passive: true }));
    const timer = setInterval(() => {
      const idle = Date.now() - lastActivity.current;
      if (idle >= 5 * 60 * 1000) {
        signOut('Signed out · 5 minutes idle');
      } else if (idle >= 4 * 60 * 1000) {
        setIdleWarn(Math.ceil((5 * 60 * 1000 - idle) / 1000));
      } else {
        setIdleWarn(0);
      }
    }, 1000);
    return () => {
      events.forEach((e) => window.removeEventListener(e, bump));
      clearInterval(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  if (!user) {
    return (
      <div className="flex min-h-dvh items-center justify-center p-4 sm:p-6">
        <form onSubmit={onLogin} className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate2 p-5 sm:p-8">
          <h1 className="text-2xl font-extrabold">🚁 DroneOps Pakistan</h1>
          <p className="mt-1 text-sm text-slate-400">Intelligent Drone Mission Planning &amp; Execution Management System</p>
          <label className="mt-6 block text-sm font-semibold text-slate-300">Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" placeholder="you@example.com" autoComplete="username" required
            className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 outline-none focus:border-cyan-400" />
          <label className="mt-4 block text-sm font-semibold text-slate-300">Password</label>
          <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Your password" autoComplete="current-password" required
            className="mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 outline-none focus:border-cyan-400" />
          {notice && <p className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-300">{notice}</p>}
          {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button disabled={busy} className="mt-6 w-full rounded-xl bg-cyan-400 py-3 font-extrabold text-slate-950 disabled:opacity-50">
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
          <p className="mt-2 text-xs font-bold text-cyan-300">{apiStatus}</p>
        </form>
      </div>
    );
  }

  return (
    <div className="flex min-h-dvh">
      {menuOpen && <button aria-label="Close menu" onClick={() => setMenuOpen(false)} className="fixed inset-0 z-30 bg-black/60 lg:hidden" />}
      <aside className={`fixed inset-y-0 left-0 z-40 w-[min(16rem,85vw)] shrink-0 overflow-y-auto border-r border-slate-800 bg-slate2 p-5 transition-transform lg:static lg:translate-x-0 ${menuOpen ? 'translate-x-0' : '-translate-x-full'}`}>
        <button aria-label="Close menu" onClick={() => setMenuOpen(false)} className="absolute right-3 top-3 rounded-lg border border-slate-700 p-2 lg:hidden"><X size={18} /></button>
        <h1 className="text-lg font-extrabold">🚁 DroneOps Pakistan</h1>
        <p className="mt-1 text-xs text-slate-400">Intelligent Drone Mission Planning &amp; Execution</p>
        <nav className="mt-8 space-y-1">
          {NAV.map(([label, Icon], i) => (
            <a key={label} href="#" onClick={(e) => { e.preventDefault(); setPage(label); setMenuOpen(false); }}
               className={`flex min-h-11 items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold ${page === label ? 'bg-panel text-cyan-300' : 'text-slate-300 hover:bg-panel'}`}>
              <Icon size={18} /> {label}
            </a>
          ))}
        </nav>
        <div className="mt-10 rounded-2xl border border-slate-800 bg-panel p-4">
          <p className="text-sm font-bold">{user.name}</p>
          <p className="text-xs capitalize text-cyan-300">{user.role}</p>
          <p className="text-xs text-slate-500">{user.email}</p>
          <button onClick={onLogout} className="mt-3 flex items-center gap-2 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-red-400 hover:text-red-300">
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        {idleWarn > 0 && (
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-red-500/50 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-200">
            <span>Idle · auto sign-out in {idleWarn}s</span>
            <button onClick={() => { lastActivity.current = Date.now(); setIdleWarn(0); }}
              className="rounded-lg bg-red-400 px-3 py-1.5 text-xs font-extrabold text-slate-950">
              Stay signed in
            </button>
          </div>
        )}
        <div className="mb-4 flex items-center gap-3 lg:hidden">
          <button aria-label="Open menu" onClick={() => setMenuOpen(true)} className="rounded-xl border border-slate-700 bg-slate2 p-2.5"><Menu size={20} /></button>
          <div className="min-w-0"><p className="truncate font-extrabold">🚁 DroneOps Pakistan</p><p className="truncate text-xs text-cyan-300">{page}</p></div>
        </div>
        {page === 'Fleet Management' ? (
          <FleetPage user={user} />
        ) : page === 'Mission Management' ? (
          <MissionsPage user={user} />
        ) : page === 'Mission Planner' ? (
          <PlannerPage user={user} />
        ) : page === 'Scenario Lab' ? (
          <ScenarioLabPage user={user} />
        ) : page === 'Simulator' ? (
          <SimulatorPage user={user} />
        ) : page === 'Analytics' ? (
          <AnalyticsPage user={user} />
        ) : page === 'Quality Center' ? (
          <QualityCenterPage user={user} />
        ) : page === 'Command Dashboard' ? (
          <DashboardPage user={user} apiStatus={apiStatus} />
        ) : (
          <>
            <h2 className="text-2xl font-extrabold">{page}</h2>
            <p className="mt-3 max-w-2xl text-slate-400">
              This module is built in its own step (see the development checklist) —
              Fleet Management and the dashboard are live now.
            </p>
          </>
        )}
      </main>
    </div>
  );
}
