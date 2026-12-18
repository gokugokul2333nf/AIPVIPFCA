import { useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ArrowRight, Check, Clock, FileSearch, Keyboard, Maximize, ShieldAlert, Video, Save } from 'lucide-react';
import { Alert, Badge, Button, Card, PageHead } from '../../components/ui.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { DIFFICULTY_META, domainMeta } from '../../lib/domains.js';

function Option({ name, value, checked, onChange, icon: Icon, tone, title, desc, extra }) {
  return (
    <label className="option">
      <input type="radio" name={name} value={value} checked={checked} onChange={() => onChange(value)} />
      <span className="box">
        {Icon && <span className={`ico tone-${tone}`}><Icon /></span>}
        <span className="grow"><div className="t">{title}</div><div className="d">{desc}</div>{extra}</span>
        <span className="check">{checked && <Check size={13} strokeWidth={3} />}</span>
      </span>
    </label>
  );
}

export default function StartInterview() {
  useTitle('New interview');
  const { meta } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const { data: countData } = useApi('/api/question-counts');
  const { data: dash } = useApi('/api/dashboard');
  const { data: prof } = useApi('/api/profile');
  const [params] = useSearchParams();
  const asked = meta.categories.includes(params.get('domain')) ? params.get('domain') : null;
  const [form, setForm] = useState({ category: asked || meta.categories[0], difficulty: 'Easy', mode: 'text' });
  const resume = prof?.profile?.resume_analysis;
  const suggested = resume && !resume.error ? resume.suggested_domain : null;
  const touched = useRef(!!asked);
  useEffect(() => {  // preselect the domain the resume fits best, unless the user already chose one
    if (suggested && !touched.current) {
      touched.current = true;
      const yrs = resume.experience?.years || 0;
      setForm((f) => ({ ...f, category: suggested, difficulty: yrs >= 5 ? 'Hard' : yrs >= 2 ? 'Medium' : 'Easy' }));
    }
  }, [suggested, resume]);
  const [busy, setBusy] = useState(false);
  const cfg = meta.config;
  const count = (c, d) => (countData?.counts || []).filter((r) => r.category === c && (!d || r.difficulty === d)).reduce((s, r) => s + r.n, 0);

  const start = async () => {
    setBusy(true);
    try {
      const { interview_id: id } = await api.post('/api/interviews', form);
      navigate(`/interview/${id}`);
    } catch (err) {
      toast(err.message, 'bad');
      setBusy(false);
    }
  };

  const M = domainMeta(form.category);
  return (
    <div className="stack-lg">
      <PageHead title="New interview" sub={suggested ? `Preselected from your resume: ${suggested}. Change anything you like.` : 'Choose what to practise. You can retake interviews as often as you like.'} />
      {dash?.active && (
        <Alert tone="warn" action={<Button size="sm" variant="dark" onClick={() => navigate(`/interview/${dash.active.interview_id}`)}>Resume it</Button>}>
          You have an unfinished {dash.active.category} interview. Starting a new one will abandon it.
        </Alert>
      )}
      <div className="grid g-main" style={{ alignItems: 'start' }}>
        <div className="stack-lg">
          <section className="stack">
            <h3><span className="muted">01</span> &nbsp;Domain</h3>
            <div className="grid g2">
              {meta.categories.map((c) => {
                const m = domainMeta(c);
                const fitScore = resume?.domain_fit?.[c]?.score;
                return <Option key={c} name="category" value={c} checked={form.category === c} onChange={(v) => { touched.current = true; setForm({ ...form, category: v }); }}
                  icon={m.icon} tone={m.tone} title={c} desc={m.blurb}
                  extra={<div className="row-sm small muted" style={{ marginTop: 6 }}>{count(c)} questions
                    {fitScore != null && <Badge tone={c === suggested ? 'good' : ''} icon={c === suggested ? FileSearch : undefined}>{c === suggested ? 'Best match · ' : 'Resume fit '}{Math.round(fitScore)}</Badge>}</div>} />;
              })}
            </div>
          </section>
          <section className="stack">
            <h3><span className="muted">02</span> &nbsp;Difficulty</h3>
            <div className="grid g3">
              {meta.difficulties.map((d) => (
                <Option key={d} name="difficulty" value={d} checked={form.difficulty === d} onChange={(v) => { touched.current = true; setForm({ ...form, difficulty: v }); }}
                  title={<span className="row-sm">{d} <Badge tone={DIFFICULTY_META[d].tone}>{count(form.category, d)} Qs</Badge></span>} desc={DIFFICULTY_META[d].blurb} />
              ))}
            </div>
          </section>
          <section className="stack">
            <h3><span className="muted">03</span> &nbsp;Interview mode</h3>
            <div className="grid g2">
              <Option name="mode" value="text" checked={form.mode === 'text'} onChange={(v) => setForm({ ...form, mode: v })} icon={Keyboard} tone="brand"
                title="Text interview" desc="Type your answers. Questions can be read aloud and you can dictate with your voice." />
              <Option name="mode" value="video" checked={form.mode === 'video'} onChange={(v) => setForm({ ...form, mode: v })} icon={Video} tone="good"
                title="Video interview" desc="An AI interviewer asks each question aloud while you answer on camera. Needs webcam + mic (Chrome)." />
            </div>
          </section>
        </div>

        <Card style={{ position: 'sticky', top: 88 }}>
          <div className="card-body stack">
            <div className="row">
              <span className={`kpi-icon tone-${M.tone}`} style={{ width: 44, height: 44 }}><M.icon size={22} /></span>
              <div><div className="small muted">Your interview</div><h3>{form.category}</h3></div>
            </div>
            <div className="row wrap">
              <Badge tone={DIFFICULTY_META[form.difficulty].tone}>{form.difficulty}</Badge>
              <Badge tone="brand">{form.mode === 'video' ? 'Video' : 'Text'}</Badge>
              <Badge>{cfg.questions_per_interview} questions</Badge>
            </div>
            <hr style={{ border: 0, borderTop: '1px solid var(--line)', width: '100%', margin: '4px 0' }} />
            <ul className="list-check">
              <li><Clock style={{ color: 'var(--brand)' }} />{Math.round(cfg.seconds_per_question / 60)} minutes per question; the next one opens when time runs out.</li>
              <li><Maximize style={{ color: 'var(--brand)' }} />Runs in fullscreen.</li>
              <li><ShieldAlert style={{ color: 'var(--warn)' }} />Leaving the tab or fullscreen is a warning; {cfg.max_warnings} warnings submit the interview.</li>
              <li><Save style={{ color: 'var(--good)' }} />Answers save automatically. You can resume later.</li>
            </ul>
            <Button variant="primary" size="lg" block onClick={start} loading={busy} iconRight={busy ? undefined : ArrowRight}>Enter interview room</Button>
          </div>
        </Card>
      </div>
    </div>
  );
}
