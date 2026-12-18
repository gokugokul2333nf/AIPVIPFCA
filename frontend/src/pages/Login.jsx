import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { ArrowRight, Lock, ShieldCheck, User } from 'lucide-react';
import AuthLayout from './AuthLayout.jsx';
import { Alert, Button, Field } from '../components/ui.jsx';
import { useAuth } from '../lib/auth.jsx';
import { useTitle } from '../lib/hooks.js';

const DEFAULT_ADMINS = [['admin1', 'admin123', 'Priority 3 · full access'], ['admin2', 'admin456', 'Priority 2 · edit & decide'], ['admin3', 'admin789', 'Priority 1 · view only']];

export default function Login({ role }) {
  const admin = role === 'admin';
  useTitle(admin ? 'Admin login' : 'Log in');
  const { login, meta } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ username: '', password: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    try {
      await login(form.username.trim(), form.password, role);
      const from = location.state?.from;
      navigate(from && from.startsWith(admin ? '/admin' : '/app') ? from : admin ? '/admin' : '/app', { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <AuthLayout admin={admin}>
      <div className="seg" style={{ marginBottom: 28 }}>
        <button className={!admin ? 'active' : ''} onClick={() => navigate('/login')}>Candidate</button>
        <button className={admin ? 'active' : ''} onClick={() => navigate('/admin/login')}>Admin</button>
      </div>
      <h1 style={{ fontSize: 30 }}>{admin ? 'Admin console' : 'Welcome back'}</h1>
      <p className="text-2" style={{ margin: '6px 0 26px' }}>{admin ? 'Sign in to review candidates and manage interviews.' : 'Log in to continue your interview practice.'}</p>
      <form className="stack" onSubmit={submit} noValidate>
        {error && <Alert tone="bad">{error}</Alert>}
        <Field label={admin ? 'Admin username' : 'Username or email'} htmlFor="username">
          <div className="input-icon"><User /><input id="username" className="input" autoComplete="username" autoFocus required
            value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} /></div>
        </Field>
        <Field label="Password" htmlFor="password">
          <div className="input-icon"><Lock /><input id="password" type="password" className="input" autoComplete="current-password" required
            value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></div>
        </Field>
        <Button type="submit" variant={admin ? 'dark' : 'primary'} size="lg" block loading={busy} iconRight={busy ? undefined : ArrowRight}
          icon={admin && !busy ? ShieldCheck : undefined}>
          {admin ? 'Sign in as admin' : 'Log in'}
        </Button>
      </form>
      {admin ? (
        meta?.show_default_admins && (
          <div className="creds" style={{ marginTop: 22 }}>
            <div className="label" style={{ marginBottom: 6 }}>Default admin accounts</div>
            {DEFAULT_ADMINS.map(([u, p, d]) => (
              <button key={u} type="button" onClick={() => setForm({ username: u, password: p })}>
                <span><b>{u}</b> / {p}</span><span className="muted">{d}</span>
              </button>
            ))}
            <div className="muted" style={{ marginTop: 6 }}>Click one to fill it in. Change these passwords before deploying.</div>
          </div>
        )
      ) : (
        <p className="text-2" style={{ marginTop: 22, textAlign: 'center' }}>New here? <Link to="/register">Create an account</Link></p>
      )}
    </AuthLayout>
  );
}
