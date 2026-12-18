export const tone = (v) => (v == null ? 'muted' : v >= 75 ? 'good' : v >= 60 ? 'ok' : v >= 40 ? 'warn' : 'bad');
export const toneColor = (v) => ({ good: '#14a364', ok: '#0b8fd6', warn: '#d98a06', bad: '#e0384d', muted: '#cfd3e3' })[tone(v)];
export const fmtScore = (v, digits = 0) => (v == null ? '–' : Number(v).toFixed(digits));

export function fmtDate(value, withTime = false) {
  if (!value) return '–';
  const d = new Date(String(value).replace(' ', 'T') + (String(value).includes('Z') ? '' : 'Z'));
  if (Number.isNaN(d.getTime())) return String(value).slice(0, withTime ? 16 : 10);
  return d.toLocaleString(undefined, withTime
    ? { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }
    : { day: 'numeric', month: 'short', year: 'numeric' });
}

export function fmtRelative(value) {
  if (!value) return '';
  const d = new Date(String(value).replace(' ', 'T') + 'Z');
  const s = (Date.now() - d.getTime()) / 1000;
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 86400 * 7) return `${Math.floor(s / 86400)}d ago`;
  return fmtDate(value);
}

export const initials = (name = '') => name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join('') || '?';
export const mmss = (s) => `${String(Math.floor(Math.max(0, s) / 60)).padStart(2, '0')}:${String(Math.max(0, s) % 60).padStart(2, '0')}`;
export const statusLabel = { in_progress: 'In progress', completed: 'Completed', abandoned: 'Abandoned' };
export const statusTone = { in_progress: 'warn', completed: 'good', abandoned: '' };
export const decisionTone = { pending: '', selected: 'good', rejected: 'bad' };
export const cap = (s = '') => s.charAt(0).toUpperCase() + s.slice(1);
