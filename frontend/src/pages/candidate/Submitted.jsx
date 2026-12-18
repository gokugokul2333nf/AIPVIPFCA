import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, Check, MessageSquareHeart } from 'lucide-react';
import { Button, Card, Field } from '../../components/ui.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';

function Choice({ options, value, onChange, invalid }) {
  return (
    <div className="chip-choice" role="radiogroup" style={invalid ? { outline: '1px solid var(--bad)', borderRadius: 12, padding: 4 } : undefined}>
      {options.map((o) => (
        <button key={o} type="button" role="radio" aria-checked={value === o} className={value === o ? 'active' : ''} onClick={() => onChange(o)}>{o}</button>
      ))}
    </div>
  );
}

export default function Submitted() {
  const { id } = useParams();
  useTitle('Interview submitted');
  const { meta } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const { data } = useApi(`/api/interviews/${id}/report`);
  const [form, setForm] = useState({ relevance: '', av_quality: '', easy_to_use: '', ai_accuracy: '', comments: '' });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const opts = meta.feedback_options;
  const domain = data?.interview?.category || 'interview';
  const already = data?.feedback?.length > 0;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/api/interviews/${id}/feedback`, form);
      toast('Thanks for the feedback!');
      navigate(`/app/results/${id}`);
    } catch (err) {
      setErrors(err.errors || {});
      toast(err.message, 'bad');
      setBusy(false);
    }
  };

  const questions = [
    ['relevance', `How relevant were the ${domain} questions?`],
    ['av_quality', 'How was the audio/video quality during the interview?'],
    ['easy_to_use', 'Was the interface easy to use and navigate?'],
    ['ai_accuracy', 'How accurately do you feel the AI understood your responses?'],
  ];

  return (
    <div style={{ maxWidth: 720, margin: '0 auto' }} className="stack-lg">
      <div style={{ textAlign: 'center', padding: '12px 0' }}>
        <div className="success-burst"><Check strokeWidth={3} /></div>
        <h1 style={{ marginTop: 18 }}>Interview submitted</h1>
        <p className="text-2" style={{ marginTop: 6 }}>Your answers have been evaluated. Your scorecard is ready.</p>
        <div className="row center-x" style={{ marginTop: 18 }}>
          <Button to={`/app/results/${id}`} variant="primary" iconRight={ArrowRight}>View my results</Button>
          <Button to="/app" variant="secondary">Back to dashboard</Button>
        </div>
      </div>

      {!already && (
        <Card>
          <div className="card-head">
            <div className="row"><span className="kpi-icon tone-brand"><MessageSquareHeart size={18} /></span>
              <div><h3>Quick feedback</h3><div className="sub">Four quick questions about the platform — takes 20 seconds.</div></div></div>
          </div>
          <form className="card-body stack-lg" onSubmit={submit}>
            {questions.map(([key, label], i) => (
              <Field key={key} label={<>{i + 1}. {label} <span style={{ color: 'var(--bad)' }}>*</span></>} error={errors[key] && 'Please choose an option'}>
                <Choice options={opts[key]} value={form[key]} onChange={(v) => setForm({ ...form, [key]: v })} invalid={!!errors[key]} />
              </Field>
            ))}
            <Field label="5. Any comments or suggestions?" htmlFor="comments">
              <textarea id="comments" className="textarea" rows={3} maxLength={2000} placeholder="Tell us what you liked or what we could do better…"
                value={form.comments} onChange={(e) => setForm({ ...form, comments: e.target.value })} />
            </Field>
            <div className="row end">
              <Button to={`/app/results/${id}`} variant="ghost">Skip</Button>
              <Button type="submit" variant="primary" loading={busy}>Submit feedback & see results</Button>
            </div>
          </form>
        </Card>
      )}
    </div>
  );
}
