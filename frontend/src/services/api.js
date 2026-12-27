// API client
const TOKEN_KEY = 'droneops_token';
const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
export const apiUrl = (path) => `${API_BASE}${path}`;

let memoryToken = null;
function tabStore() {
  try {
    const s = globalThis.sessionStorage;
    const probe = '__droneops_probe__';
    s.setItem(probe, '1');
    s.removeItem(probe);
    return s;
  } catch {
    return null;
  }
}
function purgeLegacy() {
  try { globalThis.localStorage?.removeItem(TOKEN_KEY); } catch { /* ignore */ }
}
purgeLegacy();

export const getToken = () => {
  purgeLegacy();
  const s = tabStore();
  return s ? s.getItem(TOKEN_KEY) : memoryToken;
};
export const setToken = (t) => {
  purgeLegacy();
  memoryToken = t || null;
  const s = tabStore();
  if (s) {
    if (t) s.setItem(TOKEN_KEY, t);
    else s.removeItem(TOKEN_KEY);
  }
};

export async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(apiUrl(path), { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(', ')
      : data.detail || `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return data;
}

export const login = (email, password) =>
  api('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
export const fetchMe = () => api('/api/auth/me');

export const register = (name, email, password) =>
  api('/api/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) });
export const forgotPassword = (email) =>
  api('/api/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) });
export const resetPassword = (email, code, newPassword) =>
  api('/api/auth/reset-password', { method: 'POST', body: JSON.stringify({ email, code, new_password: newPassword }) });
