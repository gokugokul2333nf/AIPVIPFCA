import { useNavigate } from 'react-router-dom';
import { ArrowDownRight, ArrowRight, ArrowUpRight, Award, ClipboardCheck, PlayCircle, Target, TrendingUp, UserRound } from 'lucide-react';
import { Alert, Badge, Button, Card, CardHead, Empty, ErrorState, Kpi, Loading, Meter, PageHead, ScorePill } from '../../components/ui.jsx';
import { SkillRadar, TrendChart } from '../../components/charts.jsx';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { fmtDate, fmtScore } from '../../lib/format.js';
import { domainMeta } from '../../lib/domains.js';

export default function Dashboard() {
  useTitle('Dashboard');
  const { user } = useAuth();
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi('/api/dashboard');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const { stats, dims, history, recent, active, by_category: byCat, profile_complete: profileComplete } = data;
  const first = user.name.split(' ')[0];
  const dimList = [['content', 'Content quality'], ['clarity', 'Clarity'], ['confidence', 'Confidence']];
  const weakest = dims.clarity == null ? null : dimList.reduce((a, b) => (dims[a[0]] <= dims[b[0]] ? a : b));
  const trend = stats.trend;

  return (
    <div className="stack-lg">
      <PageHead title={`Hi ${first} 👋`} sub="Here’s how your interview practice is going."
        actions={<Button to="/app/start" variant="primary" icon={PlayCircle}>Start interview</Button>} />

      {(active || !profileComplete) && (
        <div className="stack-sm">
          {active && (
            <Alert tone="warn" icon={PlayCircle} action={<Button size="sm" variant="dark" onClick={() => navigate(`/interview/${active.interview_id}`)}>Resume</Button>}>
              You have an unfinished <b>{active.category}</b> interview ({active.difficulty}, {active.mode}).
            </Alert>
          )}
          {!profileComplete && (
            <Alert tone="info" icon={UserRound} action={<Button size="sm" to="/app/profile">Complete profile</Button>}>
              Add your phone, skills and resume so recruiters can review them alongside your results.
            </Alert>
          )}
        </div>
      )}

      <div className="grid g4">
        <Kpi label="Interviews completed" value={stats.count} icon={ClipboardCheck} tone="brand" foot={`${stats.passed} passed`} />
        <Kpi label="Average score" value={fmtScore(stats.avg, 1)} icon={TrendingUp} tone="ok" foot="Across all sessions" />
        <Kpi label="Best score" value={fmtScore(stats.best, 1)} icon={Award} tone="good" foot={stats.best >= 60 ? 'Above the pass mark' : 'Pass mark is 60'} />
        <Kpi label="Last session" value={fmtScore(stats.last, 1)} icon={Target} tone="warn"
          foot={trend == null ? 'Complete two sessions to see a trend' : (
            <span className={`delta ${trend >= 0 ? 'up' : 'down'}`}>{trend >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}{Math.abs(trend)} vs previous</span>)} />
      </div>

      <div className="grid g-main">
        <Card>
          <CardHead title="Score trend" sub={`Your last ${history.length || 0} completed interviews`} />
          <div className="card-body">
            {history.length ? (
              <TrendChart points={history.map((h, i) => ({ label: `#${i + 1}`, value: h.score ?? 0, sub: `${h.category} · ${fmtDate(h.interview_date)}` }))} />
            ) : (
              <Empty icon={TrendingUp} title="No data yet" action={<Button to="/app/start" variant="primary" size="sm">Take your first interview</Button>}>
                Your score trend appears after your first interview.
              </Empty>
            )}
          </div>
        </Card>
        <Card>
          <CardHead title="Skill profile" sub="Average of all sessions" />
          <div className="card-body stack">
            <SkillRadar dims={dims} />
            {weakest && (
              <div className="panel-soft row" style={{ alignItems: 'flex-start' }}>
                <Target size={18} style={{ color: 'var(--brand)', flex: 'none', marginTop: 2 }} />
                <div className="small"><b>Next goal:</b> lift your {weakest[1].toLowerCase()} from {Math.round(dims[weakest[0]])} to {Math.min(100, Math.ceil((dims[weakest[0]] + 1) / 10) * 10)}.</div>
              </div>
            )}
          </div>
        </Card>
      </div>

      <div className="grid g-main">
        <Card>
          <CardHead title="Recent interviews" action={<Button to="/app/history" variant="ghost" size="sm" iconRight={ArrowRight}>View all</Button>} />
          {recent.length ? (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Domain</th><th>Level</th><th>Date</th><th>Score</th><th>Result</th></tr></thead>
                <tbody>
                  {recent.map((r) => {
                    const M = domainMeta(r.category);
                    return (
                      <tr key={r.interview_id} className="clickable" onClick={() => navigate(`/app/results/${r.interview_id}`)}>
                        <td><div className="row"><span className={`kpi-icon tone-${M.tone}`} style={{ width: 30, height: 30 }}><M.icon size={15} /></span><b>{r.category}</b></div></td>
                        <td>{r.difficulty}</td>
                        <td className="muted">{fmtDate(r.interview_date)}</td>
                        <td><ScorePill value={r.score} /></td>
                        <td><Badge tone={r.result_status === 'Pass' ? 'good' : 'bad'} dot>{r.result_status}</Badge></td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : <Empty title="No interviews yet">Start one to see it here.</Empty>}
        </Card>
        <Card>
          <CardHead title="By domain" />
          <div className="card-body stack">
            {byCat.length ? byCat.map((c) => <Meter key={c.category} label={`${c.category} · ${c.n}`} value={c.avg} />)
              : <Empty title="Nothing yet">Domain averages show up here.</Empty>}
          </div>
        </Card>
      </div>
    </div>
  );
}
