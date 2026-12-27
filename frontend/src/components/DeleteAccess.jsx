import { useCallback, useEffect, useState } from 'react';
import { Trash2, ShieldQuestion, Clock, CheckCircle2 } from 'lucide-react';
import { api } from '../services/api.js';

// Shared cache
let cache = { at: 0, rows: null, promise: null };
export function invalidateAccessCache() { cache = { at: 0, rows: null, promise: null }; }
export async function fetchAccessRequests(force = false) {
  if (!force && cache.rows && Date.now() - cache.at < 5000) return cache.rows;
  if (!force && cache.promise) return cache.promise;
  cache.promise = api('/api/access-requests').then((rows) => {
    cache = { at: Date.now(), rows, promise: null };
    return rows;
  }).catch((e) => { cache.promise = null; throw e; });
  return cache.promise;
}

/**
 * Admin: direct delete. Planner/Operator: request one-time access,
 * then delete once after Admin approval (auto-revoked by backend).
 */
export default function DeleteAccess({
  user, resourceType, resourceId, label = 'Delete', confirmText,
  onDelete, onNotice, onError, className, iconOnly = false,
}) {
  const isAdmin = user?.role === 'admin';
  const [request, setRequest] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (force = false) => {
    if (isAdmin) return;
    try {
      const rows = await fetchAccessRequests(force);
      const mine = rows.filter((r) => r.resource_type === resourceType
        && r.resource_id === resourceId && r.action === 'delete');
      setRequest(mine.find((r) => r.status === 'approved')
        || mine.find((r) => r.status === 'pending') || mine[0] || null);
    } catch { /* keep last state */ }
  }, [isAdmin, resourceType, resourceId]);

  useEffect(() => {
    load();
    if (isAdmin) return undefined;
    const t = setInterval(() => load(true), 10000);
    return () => clearInterval(t);
  }, [load, isAdmin]);

  const base = className
    || 'flex items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-bold hover:border-red-400 hover:text-red-300 disabled:opacity-50';

  async function doDelete() {
    if (confirmText && !window.confirm(confirmText)) return;
    setBusy(true);
    try {
      await onDelete();
      invalidateAccessCache();
      if (!isAdmin) onNotice?.('Deleted. One-time access used and revoked.');
    } catch (e) { onError?.(e.message); } finally { setBusy(false); }
  }

  async function requestAccess() {
    setBusy(true);
    try {
      const row = await api('/api/access-requests', {
        method: 'POST',
        body: JSON.stringify({ resource_type: resourceType, resource_id: resourceId }),
      });
      invalidateAccessCache();
      setRequest(row);
      onNotice?.('Delete access requested. An administrator must approve it.');
    } catch (e) { onError?.(e.message); load(true); } finally { setBusy(false); }
  }

  if (isAdmin || request?.status === 'approved') {
    return (
      <button onClick={doDelete} disabled={busy} className={base}
        title={isAdmin ? label : 'Approved once — access ends after this delete'}>
        <Trash2 size={14} />
        {!iconOnly && (isAdmin ? label : `${label} (approved once)`)}
        {iconOnly && !isAdmin && <CheckCircle2 size={12} className="text-emerald-300" />}
      </button>
    );
  }
  if (request?.status === 'pending') {
    return (
      <button disabled className={base} title="Waiting for Admin approval">
        <Clock size={14} /> {!iconOnly && 'Delete pending'}
      </button>
    );
  }
  return (
    <button onClick={requestAccess} disabled={busy} className={base}
      title="Delete is Admin-only — request one-time access">
      <ShieldQuestion size={14} />
      {!iconOnly && (request?.status === 'denied' ? 'Request delete again' : 'Request delete')}
    </button>
  );
}
