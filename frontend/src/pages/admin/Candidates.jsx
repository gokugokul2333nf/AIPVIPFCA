import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileText, Search, Users } from 'lucide-react';
import { Card, Empty, ErrorState, Loading, PageHead, Person, ScorePill } from '../../components/ui.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { fmtDate } from '../../lib/format.js';

export default function AdminCandidates() {
  useTitle('Candidates');
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi('/api/admin/users');
  const [q, setQ] = useState('');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const needle = q.toLowerCase();
  const list = data.users.filter((u) => !needle || [u.name, u.username, u.email, u.skills].some((v) => (v || '').toLowerCase().includes(needle)));

  return (
    <div className="stack-lg">
      <PageHead title="Candidates" sub={`${data.users.length} registered candidate${data.users.length === 1 ? '' : 's'}`} />
      <Card pad style={{ padding: 14 }}>
        <div className="input-icon"><Search /><input className="input compact" style={{ width: '100%' }} placeholder="Search by name, username, email or skill" value={q} onChange={(e) => setQ(e.target.value)} /></div>
      </Card>
      <Card>
        {list.length ? (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Candidate</th><th>Email</th><th>Phone</th><th>Skills</th><th>Resume</th><th>Resume fit</th><th>Interviews</th><th>Average</th><th>Joined</th></tr></thead>
            <tbody>{list.map((u) => (
              <tr key={u.user_id} className="clickable" onClick={() => navigate(`/admin/candidates/${u.user_id}`)}>
                <td><Person name={u.name} sub={`@${u.username}`} /></td>
                <td className="text-2">{u.email}</td>
                <td className="text-2 nowrap">{u.phone || '–'}</td>
                <td style={{ maxWidth: 240 }}>{u.skills ? <div className="tags">{u.skills.split(',').slice(0, 3).map((s) => <span key={s} className="tag">{s.trim()}</span>)}</div> : <span className="muted">–</span>}</td>
                <td>{u.resume ? <a href={`/files/resume/${u.user_id}`} onClick={(e) => e.stopPropagation()} className="row-sm"><FileText size={15} />Download</a> : <span className="muted">–</span>}</td>
                <td className="small">{u.resume_domain ? <><div>{u.resume_domain}</div><div className="muted">{u.resume_years ?? 0} yrs · resume {u.resume_quality}/100</div></> : <span className="muted">–</span>}</td>
                <td className="tnum">{u.interviews}</td>
                <td>{u.avg_score != null ? <ScorePill value={u.avg_score} digits={1} /> : <span className="muted">–</span>}</td>
                <td className="muted nowrap">{fmtDate(u.created_at)}</td>
              </tr>))}
            </tbody>
          </table></div>
        ) : <Empty icon={Users} title={q ? 'No matches' : 'No candidates yet'} />}
      </Card>
    </div>
  );
}
