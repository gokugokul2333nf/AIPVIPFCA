import { useNavigate } from 'react-router-dom';
import { ArrowRight, BadgeCheck, ClipboardList, Gauge, HelpCircle, Radio, TrendingUp, Trophy, Users } from 'lucide-react';
import { Badge, Button, Card, CardHead, Empty, ErrorState, Kpi, Loading, PageHead, Person, ScorePill } from '../../components/ui.jsx';
import { BarList, TrendChart } from '../../components/charts.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { cap, decisionTone, fmtDate, fmtRelative, fmtScore, tone } from '../../lib/format.js';
import { DIFFICULTY_META } from '../../lib/domains.js';

export default function AdminDashboard() {
  useTitle('Admin overview');
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi('/api/admin/dashboard');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const { totals: t, recent_users: users, recent_interviews: recent, leaderboard, difficulty, domains, trend } = data;

  return (
    <div className="stack-lg">
      <PageHead title="Overview" sub="Platform activity and candidate performance at a glance."
        actions={<>
          <Button to="/admin/questions" variant="secondary" icon={HelpCircle}>Question bank</Button>
          <Button to="/admin/interviews" variant="primary" icon={ClipboardList}>All interviews</Button>
        </>} />

      <div className="grid g4">
        <Kpi label="Candidates" value={t.users} icon={Users} tone="brand" foot={`${t.questions} questions in the bank`} />
        <Kpi label="Completed interviews" value={t.interviews} icon={ClipboardList} tone="good"
          foot={t.live ? <><Radio size={13} style={{ color: 'var(--bad)' }} />{t.live} in progress now</> : 'None in progress'} />
        <Kpi label="Average score" value={fmtScore(t.avg_score, 1)} icon={Gauge} tone="ok" foot="Across all completed interviews" />
        <Kpi label="Pass rate" value={`${t.pass_rate}%`} icon={TrendingUp} tone="warn" foot={<><BadgeCheck size={13} style={{ color: 'var(--good)' }} />{t.selected} candidate{t.selected === 1 ? '' : 's'} selected</>} />
      </div>

      <div className="grid g-main">
        <Card>
          <CardHead title="Daily average score" sub="Last 14 active days" />
          <div className="card-body">
            {trend.length ? <TrendChart points={trend.map((d) => ({ label: fmtDate(d.day).replace(/,? \d{4}$/, ''), value: d.avg, sub: `${d.n} interview${d.n > 1 ? 's' : ''}` }))} />
              : <Empty icon={TrendingUp} title="No interviews yet">Scores appear once candidates complete interviews.</Empty>}
          </div>
        </Card>
        <Card>
          <CardHead title="Domains" sub="Interviews and average score" />
          <div className="card-body">
            {domains.length ? <BarList items={domains.map((d) => ({ label: `${d.category} · ${d.n}`, value: d.avg_score, right: fmtScore(d.avg_score, 1), fill: `fill-${tone(d.avg_score)}` }))} />
              : <Empty title="No data yet" />}
          </div>
        </Card>
      </div>

      <div className="grid g2">
        <Card>
          <CardHead title="Recent interviews" action={<Button to="/admin/interviews" variant="ghost" size="sm" iconRight={ArrowRight}>View all</Button>} />
          {recent.length ? (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Candidate</th><th>Domain</th><th>Score</th><th>Decision</th></tr></thead>
              <tbody>{recent.map((r) => (
                <tr key={r.interview_id} className="clickable" onClick={() => navigate(`/admin/interviews/${r.interview_id}`)}>
                  <td><Person name={r.name} sub={fmtRelative(r.interview_date)} /></td>
                  <td><div>{r.category}</div><div className="small muted">{r.difficulty}</div></td>
                  <td><ScorePill value={r.score} /></td>
                  <td><Badge tone={decisionTone[r.decision]}>{cap(r.decision)}</Badge></td>
                </tr>))}
              </tbody>
            </table></div>
          ) : <Empty title="No completed interviews yet" />}
        </Card>
        <Card>
          <CardHead title="Recent sign-ups" action={<Button to="/admin/candidates" variant="ghost" size="sm" iconRight={ArrowRight}>View all</Button>} />
          {users.length ? (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Candidate</th><th>Email</th><th>Joined</th></tr></thead>
              <tbody>{users.map((u) => (
                <tr key={u.user_id} className="clickable" onClick={() => navigate(`/admin/candidates/${u.user_id}`)}>
                  <td><Person name={u.name} sub={`@${u.username}`} /></td><td className="text-2">{u.email}</td><td className="muted">{fmtDate(u.created_at)}</td>
                </tr>))}
              </tbody>
            </table></div>
          ) : <Empty title="No candidates yet" />}
        </Card>
      </div>

      <div className="grid g-main">
        <Card>
          <CardHead title="Candidate leaderboard" sub="Ranked by average score" />
          {leaderboard.length ? (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>#</th><th>Candidate</th><th>Interviews</th><th>Average</th><th>Best</th><th>Worst</th></tr></thead>
              <tbody>{leaderboard.map((u, i) => (
                <tr key={u.user_id} className="clickable" onClick={() => navigate(`/admin/candidates/${u.user_id}`)}>
                  <td>{i < 3 && u.avg_score != null ? <Trophy size={16} style={{ color: ['#d9a406', '#94a3b8', '#b45309'][i] }} /> : <span className="muted">{i + 1}</span>}</td>
                  <td><Person name={u.name} sub={`@${u.username}`} /></td>
                  <td className="tnum">{u.interviews}</td>
                  <td>{u.avg_score != null ? <ScorePill value={u.avg_score} digits={1} /> : <span className="muted">–</span>}</td>
                  <td className="tnum">{fmtScore(u.best, 1)}</td><td className="tnum">{fmtScore(u.worst, 1)}</td>
                </tr>))}
              </tbody>
            </table></div>
          ) : <Empty title="No candidates yet" />}
        </Card>
        <Card>
          <CardHead title="Question difficulty analysis" />
          <div className="card-body stack">
            {difficulty.map((d) => (
              <div key={d.difficulty} className="panel-soft row">
                <Badge tone={DIFFICULTY_META[d.difficulty]?.tone}>{d.difficulty}</Badge>
                <div className="grow small text-2">{d.questions} questions · {d.answered} answers scored</div>
                <ScorePill value={d.avg_score} />
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
