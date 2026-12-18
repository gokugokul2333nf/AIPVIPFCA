import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Mail, Phone, Save, Upload, X } from 'lucide-react';
import { Avatar, Button, Card, CardHead, ErrorState, Field, Loading, PageHead } from '../../components/ui.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { fmtDate } from '../../lib/format.js';
import ResumeInsights from '../../components/ResumeInsights.jsx';

function SkillsInput({ value, onChange }) {
  const [draft, setDraft] = useState('');
  const skills = value ? value.split(',').map((s) => s.trim()).filter(Boolean) : [];
  const add = (s) => {
    const v = s.trim().replace(/,$/, '');
    if (v && !skills.map((x) => x.toLowerCase()).includes(v.toLowerCase())) onChange([...skills, v].join(', '));
    setDraft('');
  };
  return (
    <div className="tag-input" onClick={(e) => e.currentTarget.querySelector('input')?.focus()}>
      {skills.map((s) => (
        <span key={s} className="tag">{s}<button type="button" aria-label={`Remove ${s}`} onClick={() => onChange(skills.filter((x) => x !== s).join(', '))}><X size={12} /></button></span>
      ))}
      <input id="skills" value={draft} placeholder={skills.length ? 'Add another…' : 'Type a skill and press Enter'}
        onChange={(e) => (e.target.value.endsWith(',') ? add(e.target.value) : setDraft(e.target.value))}
        onKeyDown={(e) => {
          if (e.key === 'Enter') { e.preventDefault(); add(draft); }
          if (e.key === 'Backspace' && !draft && skills.length) onChange(skills.slice(0, -1).join(', '));
        }}
        onBlur={() => draft && add(draft)} />
    </div>
  );
}

export default function Profile() {
  useTitle('Profile');
  const { user, refresh, meta } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [reanalysing, setReanalysing] = useState(false);
  const { data, error, loading, reload } = useApi('/api/profile');
  const [form, setForm] = useState(null);
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const fileRef = useRef();

  useEffect(() => {
    if (data) setForm({ name: data.user.name, phone: data.profile.phone || '', skills: data.profile.skills || '', experience: data.profile.experience || '' });
  }, [data]);

  if (loading || (!form && !error)) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const profile = data.profile;

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    const fd = new FormData();
    Object.entries(form).forEach(([k, v]) => fd.append(k, v));
    if (file) fd.append('resume', file);
    try {
      const res = await api.post('/api/profile', fd);
      const uploaded = !!file;
      setFile(null);
      await Promise.all([reload(), refresh()]);
      if (res.resume_warning) toast(`Profile saved, but the resume couldn’t be analysed: ${res.resume_warning}`, 'bad');
      else toast(uploaded ? 'Profile saved — your resume has been analysed' : 'Profile saved');
    } catch (err) {
      setErrors(err.errors || {});
      toast(err.message, 'bad');
    }
    setBusy(false);
  };

  const filled = [form.phone, form.skills, form.experience, profile.resume || file].filter(Boolean).length;
  const analysis = profile.resume_analysis;

  const reanalyse = async () => {
    setReanalysing(true);
    try { await api.post('/api/profile/resume/analyse'); await reload(); toast('Resume re-analysed'); } catch (err) { toast(err.message, 'bad'); }
    setReanalysing(false);
  };

  const applyResume = () => {
    const sug = analysis?.suggestions;
    if (!sug) return;
    const have = form.skills ? form.skills.split(',').map((x) => x.trim()).filter(Boolean) : [];
    const lower = have.map((x) => x.toLowerCase());
    const add = sug.skills.split(',').map((x) => x.trim()).filter((x) => x && !lower.includes(x.toLowerCase()));
    setForm({ ...form, skills: [...have, ...add].join(', '), phone: form.phone || sug.phone, experience: form.experience || sug.experience });
    toast(`Added ${add.length} skill${add.length === 1 ? '' : 's'}${!form.phone && sug.phone ? ', phone' : ''}${!form.experience && sug.experience ? ' and experience' : ''} — review, then Save changes.`, 'info');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <form className="stack-lg" onSubmit={save}>
      <PageHead title="Your profile" sub="Recruiters see this next to your interview results."
        actions={<Button type="submit" variant="primary" icon={Save} loading={busy}>{busy && file ? 'Saving & analysing resume…' : 'Save changes'}</Button>} />
      <div className="grid g-main" style={{ alignItems: 'start' }}>
        <div className="stack">
          <Card>
            <CardHead title="Personal details" />
            <div className="card-body grid g2">
              <Field label="Full name" error={errors.name} htmlFor="name">
                <input id="name" className={`input ${errors.name ? 'invalid' : ''}`} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </Field>
              <Field label="Email" hint="Contact an admin to change your email." htmlFor="email">
                <div className="input-icon"><Mail /><input id="email" className="input" value={user.email} disabled /></div>
              </Field>
              <Field label="Phone number" error={errors.phone} htmlFor="phone">
                <div className="input-icon"><Phone /><input id="phone" type="tel" className={`input ${errors.phone ? 'invalid' : ''}`} placeholder="+91 98765 43210"
                  value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
              </Field>
              <Field label="Username" htmlFor="uname"><input id="uname" className="input" value={`@${user.username}`} disabled /></Field>
            </div>
          </Card>
          <Card>
            <CardHead title="Skills & experience" />
            <div className="card-body stack">
              <Field label="Skills" hint="Press Enter or comma after each skill." htmlFor="skills">
                <SkillsInput value={form.skills} onChange={(v) => setForm({ ...form, skills: v })} />
              </Field>
              <Field label="Experience" htmlFor="experience">
                <textarea id="experience" className="textarea" rows={5} placeholder="e.g. Fresher · 6-month internship at … · final-year project on …"
                  value={form.experience} onChange={(e) => setForm({ ...form, experience: e.target.value })} />
              </Field>
            </div>
          </Card>
        </div>
        <div className="stack">
          <Card pad>
            <div className="row">
              <div style={{ transform: 'scale(1.4)', transformOrigin: 'left center', marginRight: 16 }}><Avatar name={form.name} /></div>
              <div><h3>{form.name || 'Your name'}</h3><div className="small muted">Updated {fmtDate(profile.updated_at)}</div></div>
            </div>
            <div className="meter" style={{ marginTop: 18 }}>
              <div className="meter-top"><span className="text-2">Profile completeness</span><b>{filled * 25}%</b></div>
              <div className="meter-bar"><i className="fill-brand" style={{ width: `${filled * 25}%` }} /></div>
            </div>
          </Card>
          <Card>
            <CardHead title="Resume" sub={meta.resume_ai ? 'PDF, DOCX or TXT · analysed by AI when you save' : 'PDF, DOCX or TXT · analysed when you save'} />
            <div className="card-body stack">
              <div className={`dropzone ${drag ? 'drag' : ''}`} onClick={() => fileRef.current.click()} role="button" tabIndex={0}
                onKeyDown={(e) => e.key === 'Enter' && fileRef.current.click()}
                onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
                onDrop={(e) => { e.preventDefault(); setDrag(false); if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]); }}>
                <Upload size={22} style={{ color: 'var(--brand)' }} />
                <div style={{ fontWeight: 600, marginTop: 6 }}>{file ? file.name : 'Drop your resume here'}</div>
                <div className="small muted">{file ? 'Will upload when you save' : 'or click to browse'}</div>
                <input ref={fileRef} type="file" accept=".pdf,.doc,.docx,.txt" hidden onChange={(e) => setFile(e.target.files[0] || null)} />
              </div>
              {errors.resume && <span className="err small" style={{ color: 'var(--bad)' }}>{errors.resume}</span>}
              {profile.resume && (
                <a className="panel-soft row" href={`/files/resume/${user.user_id}`}>
                  <FileText size={18} /><span className="grow">{profile.resume}</span><span className="small">Download</span>
                </a>
              )}
            </div>
          </Card>
        </div>
      </div>
      {analysis ? (
        <ResumeInsights analysis={analysis} analysedAt={profile.resume_analysed_at} onReanalyse={reanalyse} reanalysing={reanalysing}
          onApply={analysis.suggestions ? applyResume : undefined} onStart={(d) => navigate(`/app/start?domain=${encodeURIComponent(d)}`)} />
      ) : profile.resume ? (
        <Card pad className="row between wrap">
          <div><b>Analyse your resume</b><div className="small muted">Extract skills, experience and the interview domain that fits you best.</div></div>
          <Button variant="primary" icon={Save} loading={reanalysing} onClick={reanalyse}>Analyse resume</Button>
        </Card>
      ) : null}
    </form>
  );
}
