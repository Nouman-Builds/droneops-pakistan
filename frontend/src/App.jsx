import { useEffect, useRef, useState } from 'react';
import { LayoutDashboard, Plane, Map, FlaskConical, ShieldCheck, BarChart3, LogOut, Rocket, Menu, X, Bell } from 'lucide-react';
import { apiUrl, fetchMe, forgotPassword, getToken, login, register, resetPassword, setToken } from './services/api.js';
import FleetPage from './pages/FleetPage.jsx';
import MissionsPage from './pages/MissionsPage.jsx';
import PlannerPage from './pages/PlannerPage.jsx';
import ScenarioLabPage from './pages/ScenarioLabPage.jsx';
import SimulatorPage from './pages/SimulatorPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import AnalyticsPage from './pages/AnalyticsPage.jsx';
import QualityCenterPage from './pages/QualityCenterPage.jsx';
import { fetchAccessRequests, invalidateAccessCache } from './components/DeleteAccess.jsx';
import { api } from './services/api.js';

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
  const [authMode, setAuthMode] = useState('login');
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [accessRows, setAccessRows] = useState([]);
  const [bellOpen, setBellOpen] = useState(false);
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
  function switchMode(mode) { setAuthMode(mode); setError(''); setNotice(''); }
  async function onRegister(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const data = await register(name, email, password);
      setToken(data.access_token); lastActivity.current = Date.now(); setUser(data.user);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function onForgot(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const data = await forgotPassword(email);
      setNotice(data.message); setAuthMode('reset');
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }
  async function onReset(e) {
    e.preventDefault(); setBusy(true); setError('');
    try {
      const data = await resetPassword(email, code, password);
      setPassword(''); setCode(''); setAuthMode('login'); setNotice(data.message);
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  }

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

  // Access requests bell
  useEffect(() => {
    if (!user) return undefined;
    let live = true;
    const load = () => fetchAccessRequests(true)
      .then((rows) => { if (live) setAccessRows(rows); }).catch(() => {});
    load();
    const t = setInterval(load, 15000);
    return () => { live = false; clearInterval(t); };
  }, [user, page]);

  async function decideAccess(row, approve) {
    try {
      await api(`/api/access-requests/${row.id}/${approve ? 'approve' : 'deny'}`, { method: 'POST' });
      invalidateAccessCache();
      setAccessRows(await fetchAccessRequests(true));
    } catch (e) { setError(e.message); }
  }

  if (!user) {
    const inputCls = "mt-1 w-full rounded-xl border border-slate-700 bg-panel px-3 py-2.5 outline-none focus:border-cyan-400";
    const linkCls = "text-sm font-bold text-cyan-300 hover:underline";
    const titles = { login: 'Welcome back', register: 'Create an account', forgot: 'Forgot password', reset: 'Reset password' };
    const handlers = { login: onLogin, register: onRegister, forgot: onForgot, reset: onReset };
    const buttons = { login: busy ? 'Signing in…' : 'Sign in', register: busy ? 'Creating…' : 'Create account', forgot: busy ? 'Sending…' : 'Send reset code', reset: busy ? 'Updating…' : 'Update password' };
    return (
      <div className="flex min-h-dvh items-center justify-center p-4 sm:p-6">
        <form onSubmit={handlers[authMode]} className="w-full max-w-md rounded-3xl border border-slate-800 bg-slate2 p-5 sm:p-8">
          <h1 className="text-2xl font-extrabold">🚁 DroneOps Pakistan</h1>
          <p className="mt-1 text-sm text-slate-400">Intelligent Drone Mission Planning &amp; Execution Management System</p>
          <h2 className="mt-6 text-lg font-extrabold">{titles[authMode]}</h2>
          {authMode === 'register' && (<>
            <label className="mt-4 block text-sm font-semibold text-slate-300">Full name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" autoComplete="name" required className={inputCls} />
          </>)}
          <label className="mt-4 block text-sm font-semibold text-slate-300">Email</label>
          <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" placeholder="you@example.com" autoComplete="username" required className={inputCls} />
          {authMode === 'reset' && (<>
            <label className="mt-4 block text-sm font-semibold text-slate-300">Reset code</label>
            <input value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} inputMode="numeric" placeholder="6-digit code" required className={inputCls} />
          </>)}
          {authMode !== 'forgot' && (<>
            <label className="mt-4 block text-sm font-semibold text-slate-300">{authMode === 'reset' ? 'New password' : 'Password'}</label>
            <input value={password} onChange={(e) => setPassword(e.target.value)} type="password" placeholder="Your password" autoComplete={authMode === 'login' ? 'current-password' : 'new-password'} required minLength={authMode === 'login' ? undefined : 8} className={inputCls} />
          </>)}
          {authMode === 'register' && <p className="mt-3 text-xs text-slate-500">New accounts start as Operator. An administrator can change your role.</p>}
          {authMode === 'forgot' && <p className="mt-3 text-xs text-slate-500">We will email a 6-digit code to your real email address.</p>}
          {notice && <p className="mt-4 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-300">{notice}</p>}
          {error && <p className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-300">{error}</p>}
          <button disabled={busy} className="mt-6 w-full rounded-xl bg-cyan-400 py-3 font-extrabold text-slate-950 disabled:opacity-50">{buttons[authMode]}</button>
          <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
            {authMode === 'login' ? (<>
              <button type="button" onClick={() => switchMode('forgot')} className={linkCls}>Forgot password?</button>
              <button type="button" onClick={() => switchMode('register')} className={linkCls}>Create an account</button>
            </>) : (
              <button type="button" onClick={() => switchMode('login')} className={linkCls}>Back to sign in</button>
            )}
          </div>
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
        <div className="relative mt-8">
          <button onClick={() => setBellOpen((v) => !v)}
            className="flex w-full items-center gap-2 rounded-xl border border-slate-700 px-3 py-2 text-sm font-bold hover:border-cyan-400">
            <Bell size={16} /> Delete access
            {(() => {
              const n = user.role === 'admin'
                ? accessRows.filter((r) => r.status === 'pending').length
                : accessRows.filter((r) => r.status === 'approved').length;
              return n > 0 && (
                <span className="ml-auto rounded-full bg-red-400 px-2 py-0.5 text-[11px] font-extrabold text-slate-950">{n}</span>
              );
            })()}
          </button>
          {bellOpen && (
            <div className="mt-2 max-h-80 space-y-2 overflow-y-auto rounded-2xl border border-slate-700 bg-panel p-3">
              {accessRows.length === 0 && (
                <p className="text-xs text-slate-400">No delete access requests.</p>
              )}
              {accessRows.slice(0, 20).map((r) => (
                <div key={r.id} className="rounded-xl border border-slate-800 bg-slate2 p-3 text-xs">
                  <p className="font-bold capitalize">{r.resource_type.replaceAll('_', ' ')}: {r.resource_label}</p>
                  <p className="mt-1 text-slate-400">
                    {r.requester_name} ({r.requester_role}) · {r.status}
                    {r.status === 'approved' && ' · one delete only'}
                    {r.status === 'used' && ' · access revoked'}
                  </p>
                  {user.role === 'admin' && r.status === 'pending' && (
                    <div className="mt-2 flex gap-2">
                      <button onClick={() => decideAccess(r, true)}
                        className="rounded-lg bg-emerald-400 px-3 py-1 font-extrabold text-slate-950">Approve once</button>
                      <button onClick={() => decideAccess(r, false)}
                        className="rounded-lg border border-red-500/50 px-3 py-1 font-extrabold text-red-300">Deny</button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
        <div className="mt-6 rounded-2xl border border-slate-800 bg-panel p-4">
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
