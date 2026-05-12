const API_STORAGE_KEY = 'SODERA_API_URL';

export function normalizeApiUrl(value: string) {
  let url = (value || '').trim();
  if (!url) return 'http://localhost:8000/api';
  url = url.replace(/\/+$/, '');
  if (!url.endsWith('/api')) url = `${url}/api`;
  return url;
}

function bootstrapApiUrlFromQuery() {
  try {
    const params = new URLSearchParams(window.location.search);
    const fromQuery = params.get('api') || params.get('backend');
    if (fromQuery) {
      const normalized = normalizeApiUrl(fromQuery);
      localStorage.setItem(API_STORAGE_KEY, normalized);
      params.delete('api');
      params.delete('backend');
      const clean = `${window.location.pathname}${params.toString() ? `?${params.toString()}` : ''}${window.location.hash}`;
      window.history.replaceState({}, '', clean);
      return normalized;
    }
  } catch {}
  return null;
}

export function getApiUrl() {
  const fromQuery = bootstrapApiUrlFromQuery();
  if (fromQuery) return fromQuery;
  const saved = localStorage.getItem(API_STORAGE_KEY);
  return normalizeApiUrl(saved || import.meta.env.VITE_API_URL || 'http://localhost:8000/api');
}

export function setApiUrl(value: string) {
  localStorage.setItem(API_STORAGE_KEY, normalizeApiUrl(value));
}

export function resetApiUrl() {
  localStorage.removeItem(API_STORAGE_KEY);
}

export function getToken() { return localStorage.getItem('token') || ''; }
export function setToken(token: string) { localStorage.setItem('token', token); }
export function clearToken() { localStorage.removeItem('token'); }

export async function api(path: string, options: RequestInit = {}) {
  const headers: any = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData)) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const res = await fetch(`${getApiUrl()}${path}`, { ...options, headers });
  if (!res.ok) {
    let msg = `Error ${res.status}`;
    try { const data = await res.json(); msg = data.detail || JSON.stringify(data); } catch {}
    throw new Error(msg);
  }
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

export const fmtMoney = (n: any) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS' }).format(Number(n || 0));
export const todayISO = () => new Date().toISOString().slice(0,10);
