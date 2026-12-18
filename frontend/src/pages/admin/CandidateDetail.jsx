import { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Award, ClipboardCheck, FileText, Gauge, Mail, Phone, Trash2 } from 'lucide-react';
import { Avatar, Badge, Button, Card, CardHead, Empty, ErrorState, Kpi, Loading, PageHead, ScorePill, useConfirm } from '../../components/ui.jsx';
import { SkillRadar, TrendChart } from '../../components/charts.jsx';
import { useToast } from '../../components/Toast.jsx';
import { api } from '../../lib/api.js';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import ResumeInsights from '../../components/ResumeInsights.jsx';
import { cap, decisionTone, fmtDate, fmtScore, statusLabel, statusTone } from '../../lib/format.js';

export default function AdminCandidateDetail() {
  const { id } = useParams();
  const { user: me } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const confirm = useConfirm();
  const { data, error, loading, reload } = useApi(`/api/admin/users/${id}`);
  const [reanalysing, setReanalysing] = useState(false);
  useTitle(data?.user?.name || 'Candidate');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const { user, profile, stats, dims, history, interviews } = data;

  const performance = {};
  interviews.filter((i) => i.status === 'completed' && i.score != null).forEach((i) => {
    (performance[i.category] ||= []).push(i.score);
  });
  Object.keys(performance).forEach((k) => { performance[k] = performance[k].reduce((a, b) => a + b, 0) / performance[k].length; });

  const reanalyse = async () => {
    setReanalysing(true);
    try { await api.post(`/api/admin/users/${id}/resume/analyse`); await reload(); toast('Resume re-analysed'); } catch (err) { toast(err.message, 'bad'); }
    setReanalysing(false);
  };

  const remove = async () => {
    if (!(await confirm({ title: `Delete ${user.name}?`, body: 'Their account, profile, resume, interviews and recordings will be removed permanently.', confirm: 'Delete candidate', danger: true }))) return;
    try { await api.del(`/api/admin/users/${id}`); toast('Candidate deleted'); navigate('/admin/candidates'); } catch (err) { toast(err.message, 'bad'); }
  };

  return (
    <div className="stack-lg">
      <PageHead title={user.name} sub={`@${user.username} · joined ${fmtDate(user.created_at)}`}
        actions={<>
          <Button variant="ghost" icon={ArrowLeft} onClick={() => navigate(-1)}>Back</Button>
          {me.priority >= 3 && <Button variant="danger-ghost" icon={Trash2} onClick={remove}>Delete candidate</Button>}
        </>} />
      <div className="grid g4">
        <Kpi label="Interviews" value={stats.count} icon={ClipboardCheck} tone="brand" foot={`${stats.passed} passed`} />
        <Kpi label="Average" value={fmtScore(stats.avg, 1)} icon={Gauge} tone="ok" />
        <Kpi label="Best" value={fmtScore(stats.best, 1)} icon={Award} tone="good" />
        <Kpi label="Last" value={fmtScore(stats.last, 1)} icon={Gauge} tone="warn" foot={stats.trend != null ? `${stats.trend >= 0 ? '+' : ''}${stats.trend} vs previous` : ''} />
      </div>
      <div className="grid g3">
        <Card>
          <CardHead title="Profile" />
          <div className="card-body stack">
            <div className="row"><Avatar name={user.name} /><div><b>{user.name}</b><div className="small muted">@{user.username}</div></div></div>
            <div className="stack-sm small text-2">
              <div className="row-sm"><Mail size={14} />{user.email}</div>
              <div className="row-sm"><Phone size={14} />{profile.phone || 'No phone'}</div>
            </div>
            {profile.skills && <div className="tags">{profile.skills.split(',').map((s) => s.trim()).filter(Boolean).map((s) => <span key={s} className="tag">{s}</span>)}</div>}
            <p className="small text-2 pre-line">{profile.experience || 'No experience added.'}</p>
            {profile.resume && <a className="panel-soft row" href={`/files/resume/${user.user_id}`}><FileText size={16} /><span className="grow small">{profile.resume}</span></a>}
          </div>
        </Card>
        <Card>
          <CardHead title="Skill profile" />
          <div className="card-body"><SkillRadar dims={dims} /></div>
        </Card>
        <Card>
          <CardHead title="Score trend" />
          <div className="card-body">{history.length ? <TrendChart height={260} points={history.map((h, i) => ({ label: `#${i + 1}`, value: h.score ?? 0, sub: h.category }))} /> : <Empty title="No completed interviews" />}</div>
        </Card>
      </div>
      {profile.resume_analysis ? (
        <ResumeInsights analysis={profile.resume_analysis} analysedAt={profile.resume_analysed_at} admin performance={performance}
          onReanalyse={me.priority >= 2 ? reanalyse : undefined} reanalysing={reanalysing} />
      ) : profile.resume && me.priority >= 2 ? (
        <Card pad className="row between wrap">
          <div><b>Resume not analysed yet</b><div className="small muted">Uploaded before resume analysis existed.</div></div>
          <Button variant="primary" loading={reanalysing} onClick={reanalyse}>Analyse resume</Button>
        </Card>
      ) : null}
      <Card>
        <CardHead title="All interviews" />
        {interviews.length ? (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>#</th><th>Domain</th><th>Mode</th><th>Date</th><th>Status</th><th>Score</th><th>Warnings</th><th>Decision</th></tr></thead>
            <tbody>{interviews.map((i) => (
              <tr key={i.interview_id} className="clickable" onClick={() => navigate(`/admin/interviews/${i.interview_id}`)}>
                <td className="muted tnum">{i.interview_id}</td>
                <td><div>{i.category}</div><div className="small muted">{i.difficulty}</div></td>
                <td>{cap(i.mode)}</td><td className="muted nowrap">{fmtDate(i.interview_date, true)}</td>
                <td><Badge tone={statusTone[i.status]} dot>{statusLabel[i.status]}</Badge></td>
                <td>{i.score != null ? <ScorePill value={i.score} /> : <span className="muted">–</span>}</td>
                <td className="tnum">{i.warnings}</td>
                <td><Badge tone={decisionTone[i.decision]}>{cap(i.decision)}</Badge></td>
              </tr>))}
            </tbody>
          </table></div>
        ) : <Empty title="No interviews yet" />}
      </Card>
    </div>
  );
}
