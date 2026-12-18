import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { History as HistoryIcon, PlayCircle } from 'lucide-react';
import { Badge, Button, Card, Empty, ErrorState, Loading, PageHead, ScorePill } from '../../components/ui.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { cap, decisionTone, fmtDate, statusLabel, statusTone } from '../../lib/format.js';
import { domainMeta } from '../../lib/domains.js';

export default function HistoryPage() {
  useTitle('History');
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi('/api/interviews');
  const [filter, setFilter] = useState('all');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const list = data.interviews.filter((i) => filter === 'all' || i.status === filter);

  const open = (i) => {
    if (i.status === 'completed') navigate(`/app/results/${i.interview_id}`);
    else if (i.status === 'in_progress') navigate(`/interview/${i.interview_id}`);
  };

  return (
    <div className="stack-lg">
      <PageHead title="Interview history" sub={`${data.interviews.length} interview${data.interviews.length === 1 ? '' : 's'} so far`}
        actions={<Button to="/app/start" variant="primary" icon={PlayCircle}>New interview</Button>} />
      <div className="seg">
        {[['all', 'All'], ['completed', 'Completed'], ['in_progress', 'In progress'], ['abandoned', 'Abandoned']].map(([k, l]) => (
          <button key={k} className={filter === k ? 'active' : ''} onClick={() => setFilter(k)}>{l}</button>
        ))}
      </div>
      <Card>
        {list.length ? (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>#</th><th>Domain</th><th>Level</th><th>Mode</th><th>Date</th><th>Status</th><th>Score</th><th>Result</th><th>Recruiter</th></tr></thead>
              <tbody>
                {list.map((i) => {
                  const M = domainMeta(i.category);
                  return (
                    <tr key={i.interview_id} className={i.status !== 'abandoned' ? 'clickable' : ''} onClick={() => open(i)}>
                      <td className="muted tnum">{i.interview_id}</td>
                      <td><div className="row"><M.icon size={16} style={{ color: 'var(--text-2)' }} /><b>{i.category}</b></div></td>
                      <td>{i.difficulty}</td>
                      <td>{cap(i.mode)}</td>
                      <td className="muted nowrap">{fmtDate(i.interview_date, true)}</td>
                      <td><Badge tone={statusTone[i.status]} dot>{statusLabel[i.status]}</Badge></td>
                      <td>{i.score != null ? <ScorePill value={i.score} /> : <span className="muted">–</span>}</td>
                      <td>{i.result_status ? <Badge tone={i.result_status === 'Pass' ? 'good' : 'bad'}>{i.result_status}</Badge> : <span className="muted">–</span>}</td>
                      <td>{i.status === 'completed' ? <Badge tone={decisionTone[i.decision]}>{cap(i.decision)}</Badge> : <span className="muted">–</span>}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : <Empty icon={HistoryIcon} title="Nothing here yet" action={<Button to="/app/start" variant="primary" size="sm">Start an interview</Button>} />}
      </Card>
    </div>
  );
}
