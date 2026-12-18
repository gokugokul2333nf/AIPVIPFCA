import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import AuthLayout from './AuthLayout.jsx';
import { Alert, Button, Field } from '../components/ui.jsx';
import { useAuth } from '../lib/auth.jsx';
import { useToast } from '../components/Toast.jsx';
import { useTitle } from '../lib/hooks.js';

const FIELDS = [
  ['name', 'Full name', 'text', 'name'],
  ['username', 'Username', 'text', 'username', '3–30 letters, numbers, dots or underscores'],
  ['email', 'Email', 'email', 'email'],
  ['password', 'Password', 'password', 'new-password', 'At least 6 characters'],
  ['confirm', 'Confirm password', 'password', 'new-password'],
];

export default function Register() {
  useTitle('Create account');
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: '', username: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError('');
    setErrors({});
    try {
      await register(form);
      toast('Account created — complete your profile to get started.');
      navigate('/app/profile', { replace: true });
    } catch (err) {
      setErrors(err.errors || {});
      setError(err.message);
      setBusy(false);
    }
  };

  return (
    <AuthLayout>
      <h1 style={{ fontSize: 30 }}>Create your account</h1>
      <p className="text-2" style={{ margin: '6px 0 26px' }}>Start practising realistic interviews in minutes.</p>
      <form className="stack" onSubmit={submit} noValidate>
        {error && <Alert tone="bad">{error}</Alert>}
        <div className="grid g2" style={{ gap: 14 }}>
          {FIELDS.map(([key, label, type, ac, hint]) => (
            <div key={key} className={key === 'name' || key === 'email' ? 'span-2' : ''}>
              <Field label={label} error={errors[key]} hint={hint} htmlFor={key}>
                <input id={key} type={type} autoComplete={ac} className={`input ${errors[key] ? 'invalid' : ''}`} required
                  value={form[key]} onChange={(e) => setForm({ ...form, [key]: e.target.value })} />
              </Field>
            </div>
          ))}
        </div>
        <Button type="submit" variant="primary" size="lg" block loading={busy} iconRight={busy ? undefined : ArrowRight}>Create account</Button>
      </form>
      <p className="text-2" style={{ marginTop: 22, textAlign: 'center' }}>Already registered? <Link to="/login">Log in</Link></p>
    </AuthLayout>
  );
}
