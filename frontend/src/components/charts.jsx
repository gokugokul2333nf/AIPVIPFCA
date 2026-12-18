import { useId, useState } from 'react';
import { toneColor } from '../lib/format.js';

/** Circular score gauge (0-100). */
export function ScoreRing({ value, size = 140, stroke = 12, label = 'score', color }) {
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const v = Math.max(0, Math.min(100, value || 0));
  return (
    <div className="ring" style={{ width: size, height: size }}>
      <svg width={size} height={size}>
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#eceef6" strokeWidth={stroke} />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color || toneColor(value)} strokeWidth={stroke} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} style={{ transition: 'stroke-dashoffset .8s cubic-bezier(.2,.8,.2,1)' }} />
      </svg>
      <div className="ring-label">
        <div>
          <div className="ring-value" style={{ fontSize: size * 0.27 }}>{value == null ? '–' : Math.round(value)}</div>
          <div className="muted" style={{ fontSize: Math.max(11, size * 0.085) }}>{label}</div>
        </div>
      </div>
    </div>
  );
}

/** Area/line chart of scores. points: [{ label, value, sub }] */
export function TrendChart({ points, height = 220, passMark = 60 }) {
  const id = useId().replace(/:/g, '');
  const [hover, setHover] = useState(null);
  const W = 640, H = height, L = 34, R = 14, T = 14, B = 28;
  if (!points?.length) return null;
  const n = points.length;
  const x = (i) => (n === 1 ? (L + W - R) / 2 : L + (i * (W - L - R)) / (n - 1));
  const y = (v) => T + (1 - Math.max(0, Math.min(100, v)) / 100) * (H - T - B);
  const line = points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.value)}`).join(' ');
  const area = `${line} L${x(n - 1)},${H - B} L${x(0)},${H - B} Z`;
  const step = Math.ceil(n / 8);
  return (
    <div className="chart" style={{ position: 'relative' }}>
      <svg viewBox={`0 0 ${W} ${H}`} onMouseLeave={() => setHover(null)} role="img" aria-label="Score trend">
        <defs>
          <linearGradient id={`a${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#5b5bf6" stopOpacity=".28" /><stop offset="1" stopColor="#5b5bf6" stopOpacity="0" /></linearGradient>
          <linearGradient id={`l${id}`} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#5b5bf6" /><stop offset="1" stopColor="#9b5cf6" /></linearGradient>
        </defs>
        {[0, 25, 50, 75, 100].map((t) => (
          <g key={t}><line className="grid-line" x1={L} x2={W - R} y1={y(t)} y2={y(t)} /><text className="axis" x={L - 8} y={y(t) + 4} textAnchor="end">{t}</text></g>
        ))}
        <line className="pass" x1={L} x2={W - R} y1={y(passMark)} y2={y(passMark)} />
        {n > 1 && <path d={area} fill={`url(#a${id})`} />}
        {n > 1 && <path d={line} fill="none" stroke={`url(#l${id})`} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />}
        {points.map((p, i) => (
          <g key={i}>
            {i % step === 0 && <text className="axis" x={x(i)} y={H - 8} textAnchor="middle">{p.label}</text>}
            <rect x={x(i) - (W - L - R) / Math.max(1, n - 1) / 2} y={T} width={(W - L - R) / Math.max(1, n - 1)} height={H - T - B} fill="transparent"
              onMouseEnter={() => setHover(i)} />
            <circle cx={x(i)} cy={y(p.value)} r={hover === i ? 6 : 4} fill="#fff" stroke="#5b5bf6" strokeWidth="2.5" pointerEvents="none" />
          </g>
        ))}
        {hover != null && <line x1={x(hover)} x2={x(hover)} y1={T} y2={H - B} stroke="#5b5bf6" strokeOpacity=".25" pointerEvents="none" />}
      </svg>
      {hover != null && (
        <div className="chart-tip" style={{ left: `${(x(hover) / W) * 100}%`, top: `${(y(points[hover].value) / H) * 100}%` }}>
          <b>{Math.round(points[hover].value)}</b> · {points[hover].sub || points[hover].label}
        </div>
      )}
      <div className="legend" style={{ marginTop: 6 }}><span><i style={{ background: '#5b5bf6' }} />Score</span><span><i style={{ background: '#14a364' }} />Pass mark ({passMark})</span></div>
    </div>
  );
}

/** Horizontal bars. items: [{ label, value (0-100), right }] */
export function BarList({ items }) {
  return (
    <div className="bars">
      {items.map((it) => (
        <div className="meter" key={it.label}>
          <div className="meter-top"><span className="text-2">{it.label}</span><b>{it.right ?? Math.round(it.value ?? 0)}</b></div>
          <div className="meter-bar"><i className={it.fill || 'fill-brand'} style={{ width: `${Math.max(2, Math.min(100, it.value || 0))}%` }} /></div>
        </div>
      ))}
    </div>
  );
}

/** Three-axis skill radar (clarity / content / confidence). */
export function SkillRadar({ dims, size = 220 }) {
  const keys = [['content', 'Content'], ['clarity', 'Clarity'], ['confidence', 'Confidence']];
  const cx = size / 2, cy = size / 2 + 8, R = size / 2 - 34;
  const pt = (i, v) => {
    const a = -Math.PI / 2 + (i * 2 * Math.PI) / keys.length;
    return [cx + Math.cos(a) * R * (v / 100), cy + Math.sin(a) * R * (v / 100)];
  };
  const poly = (v) => keys.map((_, i) => pt(i, v).join(',')).join(' ');
  const shape = keys.map(([k], i) => pt(i, dims?.[k] ?? 0).join(',')).join(' ');
  return (
    <svg viewBox={`-36 0 ${size + 72} ${size}`} style={{ width: '100%', maxWidth: size + 72, display: 'block', margin: '0 auto' }} role="img" aria-label="Skill radar">
      {[25, 50, 75, 100].map((v) => <polygon key={v} points={poly(v)} fill="none" stroke="#e6e8f2" />)}
      {keys.map((_, i) => { const [x2, y2] = pt(i, 100); return <line key={i} x1={cx} y1={cy} x2={x2} y2={y2} stroke="#e6e8f2" />; })}
      <polygon points={shape} fill="rgba(91,91,246,.18)" stroke="#5b5bf6" strokeWidth="2.5" strokeLinejoin="round" />
      {keys.map(([k, label], i) => {
        const [lx, ly] = pt(i, 128);
        const [px, py] = pt(i, dims?.[k] ?? 0);
        return (
          <g key={k}>
            <circle cx={px} cy={py} r="4" fill="#fff" stroke="#5b5bf6" strokeWidth="2" />
            <text x={lx} y={ly} textAnchor="middle" dominantBaseline="middle" style={{ fontSize: 11.5, fill: '#4a5072', fontWeight: 600 }}>{label}</text>
            <text x={lx} y={ly + 14} textAnchor="middle" dominantBaseline="middle" style={{ fontSize: 11, fill: '#7c829f' }}>{dims?.[k] == null ? '–' : Math.round(dims[k])}</text>
          </g>
        );
      })}
    </svg>
  );
}
