// Small fetch wrapper for the Flask JSON API. Sends the session cookie and the CSRF token.
let csrfToken = '';
export const setCsrf = (t) => { csrfToken = t || ''; };

export class ApiError extends Error {
  constructor(message, status, errors) {
    super(message);
    this.status = status;
    this.errors = errors || {};
  }
}

async function request(method, url, data) {
  const opts = { method, credentials: 'same-origin', headers: {} };
  if (method !== 'GET') opts.headers['X-CSRF-Token'] = csrfToken;
  if (data instanceof FormData) opts.body = data;
  else if (data !== undefined) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(data);
  }
  let res;
  try {
    res = await fetch(url, opts);
  } catch {
    throw new ApiError('Network error — check your connection and that the server is running.', 0);
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(body.error || `Request failed (${res.status})`, res.status, body.errors);
  return body;
}

export const api = {
  get: (url) => request('GET', url),
  post: (url, data) => request('POST', url, data ?? {}),
  put: (url, data) => request('PUT', url, data ?? {}),
  del: (url) => request('DELETE', url),
};

export function qs(params) {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => { if (v !== '' && v != null) p.set(k, v); });
  const s = p.toString();
  return s ? `?${s}` : '';
}
