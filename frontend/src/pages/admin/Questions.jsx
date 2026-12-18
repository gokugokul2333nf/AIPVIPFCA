import { useEffect, useState } from 'react';
import { HelpCircle, Pencil, Plus, Search, Trash2 } from 'lucide-react';
import { Badge, Button, Card, Drawer, Empty, ErrorState, Field, Loading, PageHead, ScorePill, useConfirm } from '../../components/ui.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api, qs } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { DIFFICULTY_META, domainMeta } from '../../lib/domains.js';

const EMPTY = { question_text: '', category: '', difficulty: 'Easy', keywords: '', ideal_answer: '', hint: '' };

function QuestionForm({ initial, onClose, onSaved }) {
  const { meta } = useAuth();
  const toast = useToast();
  const [form, setForm] = useState({ ...EMPTY, category: meta.categories[0], ...initial });
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const editing = !!initial?.question_id;
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e?.preventDefault();
    setBusy(true);
    setErrors({});
    try {
      if (editing) await api.put(`/api/admin/questions/${initial.question_id}`, form);
      else await api.post('/api/admin/questions', form);
      toast(editing ? 'Question updated' : 'Question added');
      onSaved();
    } catch (err) {
      setErrors(err.errors || {});
      toast(err.message, 'bad');
      setBusy(false);
    }
  };

  return (
    <Drawer title={editing ? `Edit question #${initial.question_id}` : 'Add a question'} onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button variant="primary" onClick={submit} loading={busy}>{editing ? 'Save changes' : 'Add question'}</Button></>}>
      <form className="stack" onSubmit={submit}>
        {editing && initial.used > 0 && <div className="alert warn small">This question is used in {initial.used} interview{initial.used > 1 ? 's' : ''}. Edits show up in their reports.</div>}
        <Field label="Question" error={errors.question_text} htmlFor="qt">
          <textarea id="qt" className={`textarea ${errors.question_text ? 'invalid' : ''}`} rows={3} value={form.question_text} onChange={set('question_text')} autoFocus />
        </Field>
        <div className="grid g2">
          <Field label="Domain" error={errors.category} htmlFor="qc">
            <select id="qc" className="select" value={form.category} onChange={set('category')}>{meta.categories.map((c) => <option key={c}>{c}</option>)}</select>
          </Field>
          <Field label="Difficulty" error={errors.difficulty} htmlFor="qd">
            <select id="qd" className="select" value={form.difficulty} onChange={set('difficulty')}>{meta.difficulties.map((d) => <option key={d}>{d}</option>)}</select>
          </Field>
        </div>
        <Field label="Expected keywords" error={errors.keywords} htmlFor="qk"
          hint="Comma-separated concepts a good answer should mention. Use | for alternatives — e.g. encryption, phishing|malware">
          <input id="qk" className={`input ${errors.keywords ? 'invalid' : ''}`} value={form.keywords} onChange={set('keywords')} />
        </Field>
        {form.keywords && (
          <div className="tags">{form.keywords.split(',').map((k) => k.trim()).filter(Boolean).map((k) => <span key={k} className="tag">{k.replace(/\|/g, ' / ')}</span>)}</div>
        )}
        <Field label="Model answer" hint="Used for similarity scoring and shown to the candidate after the interview." htmlFor="qi">
          <textarea id="qi" className="textarea" rows={4} value={form.ideal_answer} onChange={set('ideal_answer')} />
        </Field>
        <Field label="Hint" htmlFor="qh"><input id="qh" className="input" value={form.hint} onChange={set('hint')} /></Field>
      </form>
    </Drawer>
  );
}

export default function AdminQuestions() {
  useTitle('Question bank');
  const { meta, user } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [f, setF] = useState({ category: '', difficulty: '', q: '' });
  const [q, setQ] = useState('');
  const [editing, setEditing] = useState(null);
  useEffect(() => { const t = setTimeout(() => setF((x) => ({ ...x, q })), 250); return () => clearTimeout(t); }, [q]);
  const { data, error, loading, reload } = useApi(`/api/admin/questions${qs(f)}`);
  const canEdit = user.priority >= 2;
  const canDelete = user.priority >= 3;

  const remove = async (row) => {
    if (!(await confirm({ title: 'Delete this question?', body: row.question_text, confirm: 'Delete', danger: true }))) return;
    try { await api.del(`/api/admin/questions/${row.question_id}`); toast('Question deleted'); reload(); } catch (err) { toast(err.message, 'bad'); }
  };

  return (
    <div className="stack-lg">
      <PageHead title="Question bank" sub={canEdit ? 'Questions candidates are asked, with the keywords used to score their answers.' : 'View only — editing needs admin priority 2 or higher.'}
        actions={canEdit && <Button variant="primary" icon={Plus} onClick={() => setEditing({})}>Add question</Button>} />
      <Card pad className="row wrap" style={{ padding: 14 }}>
        <div className="input-icon grow" style={{ minWidth: 220 }}><Search /><input className="input compact" style={{ width: '100%' }} placeholder="Search questions or keywords" value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <select className="select compact" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} aria-label="Domain">
          <option value="">All domains</option>{meta.categories.map((c) => <option key={c}>{c}</option>)}
        </select>
        <div className="seg">
          {['', ...meta.difficulties].map((d) => <button key={d || 'all'} className={f.difficulty === d ? 'active' : ''} onClick={() => setF({ ...f, difficulty: d })}>{d || 'All'}</button>)}
        </div>
      </Card>
      <Card>
        {loading ? <Loading /> : error ? <ErrorState error={error} onRetry={reload} /> : data.questions.length ? (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>#</th><th style={{ minWidth: 300 }}>Question</th><th>Domain</th><th>Level</th><th>Answers</th><th>Avg</th><th /></tr></thead>
            <tbody>{data.questions.map((r) => {
              const M = domainMeta(r.category);
              return (
                <tr key={r.question_id}>
                  <td className="muted tnum">{r.question_id}</td>
                  <td><div style={{ fontWeight: 500 }}>{r.question_text}</div><div className="small muted" style={{ marginTop: 3 }}>{r.keywords.replace(/\|/g, '/')}</div></td>
                  <td><div className="row-sm nowrap"><M.icon size={15} style={{ color: 'var(--text-2)' }} />{r.category}</div></td>
                  <td><Badge tone={DIFFICULTY_META[r.difficulty]?.tone}>{r.difficulty}</Badge></td>
                  <td className="tnum">{r.answered}</td>
                  <td>{r.avg_score != null ? <ScorePill value={r.avg_score} /> : <span className="muted">–</span>}</td>
                  <td>
                    <div className="row-sm end">
                      {canEdit && <button className="icon-btn light" title="Edit" aria-label="Edit question" onClick={() => setEditing(r)}><Pencil size={16} /></button>}
                      {canDelete && <button className="icon-btn light" title={r.used ? 'Used in interviews — cannot delete' : 'Delete'} aria-label="Delete question" onClick={() => remove(r)} style={{ color: 'var(--bad)' }}><Trash2 size={16} /></button>}
                    </div>
                  </td>
                </tr>
              );
            })}</tbody>
          </table></div>
        ) : <Empty icon={HelpCircle} title="No questions match" />}
      </Card>
      {editing && <QuestionForm initial={editing.question_id ? editing : null} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />}
    </div>
  );
}
