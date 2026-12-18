import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, Inbox, X } from 'lucide-react';
import { fmtScore, initials, tone } from '../lib/format.js';

export function Button({ to, variant = 'secondary', size, block, icon: Icon, iconRight: IconRight, children, className = '', loading, ...rest }) {
  const cls = ['btn', variant, size, block && 'block', className].filter(Boolean).join(' ');
  const inner = (
    <>
      {loading ? <span className="spinner" style={{ width: 16, height: 16, borderWidth: 2 }} /> : Icon && <Icon />}
      {children}
      {IconRight && <IconRight />}
    </>
  );
  if (to) return <Link to={to} className={cls} {...rest}>{inner}</Link>;
  return <button type="button" className={cls} disabled={loading || rest.disabled} {...rest}>{inner}</button>;
}

export function Card({ children, className = '', pad, hover, ...rest }) {
  return <div className={['card', pad && 'card-pad', hover && 'hover', className].filter(Boolean).join(' ')} {...rest}>{children}</div>;
}

export function CardHead({ title, sub, action }) {
  return (
    <div className="card-head">
      <div><h3>{title}</h3>{sub && <div className="sub">{sub}</div>}</div>
      {action}
    </div>
  );
}

export function Badge({ tone: t = '', children, dot, icon: Icon }) {
  return <span className={`badge ${t}`}>{dot && <span className="dot" />}{Icon && <Icon />}{children}</span>;
}

export function ScorePill({ value, digits = 0 }) {
  const t = tone(value);
  return <span className={`score-pill tone-${t}`}>{fmtScore(value, digits)}</span>;
}

export function Meter({ label, value, right }) {
  return (
    <div className="meter">
      <div className="meter-top"><span className="text-2">{label}</span><b>{right ?? (value == null ? '–' : `${Math.round(value)}`)}</b></div>
      <div className="meter-bar"><i className={`fill-${tone(value)}`} style={{ width: `${Math.max(0, Math.min(100, value || 0))}%` }} /></div>
    </div>
  );
}

export function Kpi({ label, value, icon: Icon, tone: t = 'brand', foot }) {
  return (
    <Card className="kpi">
      <div className="kpi-top"><span className="kpi-label">{label}</span>{Icon && <span className={`kpi-icon tone-${t}`}><Icon /></span>}</div>
      <div className="kpi-value tnum">{value}</div>
      {foot && <div className="kpi-foot">{foot}</div>}
    </Card>
  );
}

export function Empty({ icon: Icon = Inbox, title, children, action }) {
  return (
    <div className="empty">
      <div className="ico"><Icon size={22} /></div>
      {title && <h4>{title}</h4>}
      {children && <p className="small">{children}</p>}
      {action && <div style={{ marginTop: 8 }}>{action}</div>}
    </div>
  );
}

export const Spinner = () => <span className="spinner" />;
export const Loading = () => <div className="loading-page"><Spinner /></div>;

export function ErrorState({ error, onRetry }) {
  return (
    <Empty icon={AlertTriangle} title="Something went wrong" action={onRetry && <Button size="sm" onClick={onRetry}>Try again</Button>}>
      {error?.message || 'Please try again.'}
    </Empty>
  );
}

export function Alert({ tone: t = 'info', icon: Icon, children, action }) {
  return <div className={`alert ${t}`}>{Icon && <Icon />}<div className="grow">{children}</div>{action}</div>;
}

export function Field({ label, error, hint, children, htmlFor }) {
  return (
    <div className="field">
      {label && <label htmlFor={htmlFor}>{label}</label>}
      {children}
      {error ? <span className="err">{error}</span> : hint ? <span className="hint">{hint}</span> : null}
    </div>
  );
}

export function PageHead({ title, sub, actions }) {
  return (
    <div className="page-head">
      <div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>
      {actions && <div className="row wrap">{actions}</div>}
    </div>
  );
}

export function Avatar({ name }) {
  return <span className="avatar-chip">{initials(name)}</span>;
}

export function Person({ name, sub }) {
  return (
    <div className="person">
      <Avatar name={name} />
      <div style={{ minWidth: 0 }}><div className="n">{name}</div>{sub && <div className="s">{sub}</div>}</div>
    </div>
  );
}

export function Drawer({ title, onClose, children, footer }) {
  useEffect(() => {
    const onKey = (e) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);
  return (
    <>
      <div className="drawer-backdrop" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-label={title}>
        <div className="drawer-head"><h2 style={{ fontSize: 18 }}>{title}</h2><button className="icon-btn light" onClick={onClose} aria-label="Close"><X size={18} /></button></div>
        <div className="drawer-body">{children}</div>
        {footer && <div className="drawer-foot">{footer}</div>}
      </aside>
    </>
  );
}

/* ---------- confirm dialog (promise based) ---------- */
const ConfirmContext = createContext(async () => false);

export function ConfirmProvider({ children }) {
  const [req, setReq] = useState(null);
  const confirm = useCallback((opts) => new Promise((resolve) => setReq({ ...opts, resolve })), []);
  const close = (v) => { req?.resolve(v); setReq(null); };
  useEffect(() => {
    if (!req) return undefined;
    const onKey = (e) => e.key === 'Escape' && close(false);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });
  return (
    <ConfirmContext.Provider value={confirm}>
      {children}
      {req && (
        <div className="modal-backdrop" onClick={() => close(false)}>
          <div className="modal" role="alertdialog" aria-labelledby="confirm-title" onClick={(e) => e.stopPropagation()}>
            <h2 id="confirm-title" style={{ fontSize: 18 }}>{req.title}</h2>
            {req.body && <p className="text-2" style={{ marginTop: 8 }}>{req.body}</p>}
            <div className="row end" style={{ marginTop: 22 }}>
              <Button variant="ghost" onClick={() => close(false)}>{req.cancel || 'Cancel'}</Button>
              <Button variant={req.danger ? 'danger' : 'primary'} onClick={() => close(true)} autoFocus>{req.confirm || 'Confirm'}</Button>
            </div>
          </div>
        </div>
      )}
    </ConfirmContext.Provider>
  );
}

export const useConfirm = () => useContext(ConfirmContext);
