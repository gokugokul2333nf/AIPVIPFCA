import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ClipboardList, Search } from 'lucide-react';
import { Badge, Card, Empty, ErrorState, Loading, PageHead, Person, ScorePill } from '../../components/ui.jsx';
import { useAuth } from '../../lib/auth.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { qs } from '../../lib/api.js';
import { cap, decisionTone, fmtDate, statusLabel, statusTone } from '../../lib/format.js';

export default function AdminInterviews({ preset }) {
  const selectedView = preset === 'selected';
  useTitle(selectedView ? 'Selected candidates' : 'Interviews');
  const { meta } = useAuth();
  const navigate = useNavigate();
  const [f, setF] = useState({ status: '', decision: selectedView ? 'selected' : '', category: '', q: '' });
  const [q, setQ] = useState('');
  useEffect(() => { setF((x) => ({ ...x, decision: selectedView ? 'selected' : '' })); }, [selectedView]);
  useEffect(() => { const t = setTimeout(() => setF((x) => ({ ...x, q })), 250); return () => clearTimeout(t); }, [q]);
  const { data, error, loading, reload } = useApi(`/api/admin/interviews${qs(f)}`);

  return (
    <div className="stack-lg">
      <PageHead title={selectedView ? 'Selected candidates' : 'Interviews'}
        sub={selectedView ? 'Candidates a recruiter has marked as selected.' : 'Every interview on the platform. Click a row to open the full report.'} />
      <Card pad className="row wrap" style={{ padding: 14 }}>
        <div className="input-icon grow" style={{ minWidth: 220 }}><Search /><input className="input compact" style={{ width: '100%' }} placeholder="Search candidate name, username or email"
          value={q} onChange={(e) => setQ(e.target.value)} /></div>
        <select className="select compact" value={f.status} onChange={(e) => setF({ ...f, status: e.target.value })} aria-label="Status">
          <option value="">Any status</option><option value="completed">Completed</option><option value="in_progress">In progress</option><option value="abandoned">Abandoned</option>
        </select>
        {!selectedView && (
          <select className="select compact" value={f.decision} onChange={(e) => setF({ ...f, decision: e.target.value })} aria-label="Decision">
            <option value="">Any decision</option><option value="pending">Pending</option><option value="selected">Selected</option><option value="rejected">Rejected</option>
          </select>
        )}
        <select className="select compact" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })} aria-label="Domain">
          <option value="">Any domain</option>{meta.categories.map((c) => <option key={c}>{c}</option>)}
        </select>
      </Card>
      <Card>
        {loading ? <Loading /> : error ? <ErrorState error={error} onRetry={reload} /> : data.interviews.length ? (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>#</th><th>Candidate</th><th>Domain</th><th>Mode</th><th>Date</th><th>Status</th><th>Score</th><th>Warnings</th><th>Decision</th></tr></thead>
            <tbody>{data.interviews.map((i) => (
              <tr key={i.interview_id} className="clickable" onClick={() => navigate(`/admin/interviews/${i.interview_id}`)}>
                <td className="muted tnum">{i.interview_id}</td>
                <td><Person name={i.name} sub={`@${i.username}`} /></td>
                <td><div>{i.category}</div><div className="small muted">{i.difficulty}</div></td>
                <td>{cap(i.mode)}</td>
                <td className="muted nowrap">{fmtDate(i.interview_date, true)}</td>
                <td><Badge tone={statusTone[i.status]} dot>{statusLabel[i.status]}</Badge></td>
                <td>{i.score != null ? <ScorePill value={i.score} /> : <span className="muted">–</span>}</td>
                <td>{i.warnings ? <Badge tone="warn">{i.warnings}</Badge> : <span className="muted">0</span>}</td>
                <td><Badge tone={decisionTone[i.decision]}>{cap(i.decision)}</Badge></td>
              </tr>))}
            </tbody>
          </table></div>
        ) : <Empty icon={ClipboardList} title="No interviews match">Try clearing the filters.</Empty>}
      </Card>
    </div>
  );
}
