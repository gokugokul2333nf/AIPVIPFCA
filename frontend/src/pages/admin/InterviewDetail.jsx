import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, BadgeCheck, FileText, Mail, MessageSquareHeart, Phone, Printer, RotateCcw, Trash2, XCircle } from 'lucide-react';
import { Badge, Button, Card, CardHead, Empty, ErrorState, Loading, PageHead, Person } from '../../components/ui.jsx';
import Report from '../../components/Report.jsx';
import { ResumeSnapshot } from '../../components/ResumeInsights.jsx';
import { useToast } from '../../components/Toast.jsx';
import { useConfirm } from '../../components/ui.jsx';
import { api } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { cap, decisionTone, statusLabel } from '../../lib/format.js';

function DecisionPanel({ data, onChange }) {
  const { user } = useAuth();
  const toast = useToast();
  const { interview, profile } = data;
  const [remarks, setRemarks] = useState('');
  const [busy, setBusy] = useState('');
  const canDecide = user.priority >= 2 && interview.status === 'completed';

  const decide = async (decision) => {
    setBusy(decision);
    try {
      await api.post(`/api/admin/interviews/${interview.interview_id}/decision`, { decision, remarks });
      toast(`Marked as ${decision}`);
      setRemarks('');
      onChange();
    } catch (err) { toast(err.message, 'bad'); }
    setBusy('');
  };

  return (
    <div className="stack" style={{ position: 'sticky', top: 88 }}>
      <Card>
        <CardHead title="Recruiter decision" action={<Badge tone={decisionTone[interview.decision]}>{cap(interview.decision)}</Badge>} />
        <div className="card-body stack">
          {canDecide ? (
            <>
              <textarea className="textarea" rows={3} placeholder="Optional remarks for the candidate (replaces the AI remarks)" value={remarks} onChange={(e) => setRemarks(e.target.value)} />
              <div className="grid g2" style={{ gap: 8 }}>
                <Button variant="success" icon={BadgeCheck} onClick={() => decide('selected')} loading={busy === 'selected'}>Select</Button>
                <Button variant="danger" icon={XCircle} onClick={() => decide('rejected')} loading={busy === 'rejected'}>Reject</Button>
              </div>
              {interview.decision !== 'pending' && <Button variant="ghost" size="sm" icon={RotateCcw} onClick={() => decide('pending')}>Reset to pending</Button>}
            </>
          ) : (
            <p className="small text-2">{interview.status !== 'completed' ? 'Only completed interviews can be decided.' : 'Selecting or rejecting needs admin priority 2 or higher.'}</p>
          )}
        </div>
      </Card>
      <Card>
        <CardHead title="Candidate" />
        <div className="card-body stack">
          <Person name={interview.name} sub={`@${interview.username}`} />
          <div className="stack-sm small">
            <div className="row-sm text-2"><Mail size={14} />{interview.email}</div>
            {profile?.phone && <div className="row-sm text-2"><Phone size={14} />{profile.phone}</div>}
          </div>
          {profile?.skills && <div className="tags">{profile.skills.split(',').map((s) => s.trim()).filter(Boolean).map((s) => <span key={s} className="tag">{s}</span>)}</div>}
          {profile?.experience && <p className="small text-2 pre-line">{profile.experience}</p>}
          <ResumeSnapshot analysis={profile?.resume_analysis} domain={interview.category} />
          <div className="row wrap">
            {profile?.resume && <Button size="sm" variant="secondary" icon={FileText} onClick={() => { window.location.href = `/files/resume/${interview.user_id}`; }}>Resume</Button>}
            <Button size="sm" variant="ghost" to={`/admin/candidates/${interview.user_id}`}>Full profile</Button>
          </div>
        </div>
      </Card>
      {data.feedback?.length > 0 && (
        <Card>
          <CardHead title="Platform feedback" action={<MessageSquareHeart size={17} style={{ color: 'var(--brand)' }} />} />
          <div className="card-body stack-sm small">
            {data.feedback.map((f) => (
              <div key={f.feedback_id} className="stack-sm">
                <div className="row between"><span className="muted">Relevance</span><b>{f.relevance}</b></div>
                <div className="row between"><span className="muted">Audio/video</span><b>{f.av_quality}</b></div>
                <div className="row between"><span className="muted">Easy to use</span><b>{f.easy_to_use}</b></div>
                <div className="row between"><span className="muted">AI accuracy</span><b>{f.ai_accuracy}</b></div>
                {f.comments && <p className="panel-soft">“{f.comments}”</p>}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}

export default function AdminInterviewDetail() {
  const { id } = useParams();
  useTitle(`Interview #${id}`);
  const { user } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  const { data, error, loading, reload } = useApi(`/api/admin/interviews/${id}`);
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;

  const remove = async () => {
    if (!(await confirm({ title: 'Delete this interview?', body: 'Its answers, scores and recordings will be removed permanently.', confirm: 'Delete', danger: true }))) return;
    try { await api.del(`/api/admin/interviews/${id}`); toast('Interview deleted'); navigate('/admin/interviews'); } catch (err) { toast(err.message, 'bad'); }
  };

  return (
    <div className="stack-lg">
      <PageHead title={`${data.interview.name} · Interview #${id}`} sub={`${statusLabel[data.interview.status]} · ${data.interview.category}`}
        actions={<>
          <Button variant="ghost" icon={ArrowLeft} onClick={() => navigate(-1)}>Back</Button>
          <Button variant="secondary" icon={Printer} onClick={() => window.print()}>Print</Button>
          {user.priority >= 3 && <Button variant="danger-ghost" icon={Trash2} onClick={remove}>Delete</Button>}
        </>} />
      {data.result ? (
        <Report data={data} aside={<DecisionPanel data={data} onChange={reload} />} />
      ) : (
        <div className="grid g-main" style={{ alignItems: 'start' }}>
          <Card><Empty title="Not submitted yet">This interview is {statusLabel[data.interview.status].toLowerCase()}, so there is no scorecard.</Empty></Card>
          <DecisionPanel data={data} onChange={reload} />
        </div>
      )}
    </div>
  );
}
