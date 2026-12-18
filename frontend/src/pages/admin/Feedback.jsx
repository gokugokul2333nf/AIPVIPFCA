import { useNavigate } from 'react-router-dom';
import { MessageSquareHeart } from 'lucide-react';
import { Card, CardHead, Empty, ErrorState, Loading, PageHead, Person } from '../../components/ui.jsx';
import { BarList } from '../../components/charts.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';
import { fmtDate } from '../../lib/format.js';

const TITLES = { relevance: 'Question relevance', av_quality: 'Audio / video quality', easy_to_use: 'Easy to use', ai_accuracy: 'AI understood answers' };

export default function AdminFeedback() {
  useTitle('Feedback');
  const navigate = useNavigate();
  const { data, error, loading, reload } = useApi('/api/admin/feedback');
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  const total = data.feedback.length;

  return (
    <div className="stack-lg">
      <PageHead title="Platform feedback" sub={`${total} response${total === 1 ? '' : 's'} from candidates after their interviews`} />
      <div className="grid g4">
        {Object.entries(TITLES).map(([key, title]) => (
          <Card key={key}>
            <CardHead title={title} />
            <div className="card-body">
              {data.summary[key].length ? <BarList items={data.summary[key].map((s) => ({ label: s.value, value: (100 * s.n) / total, right: s.n }))} />
                : <p className="small muted">No responses yet.</p>}
            </div>
          </Card>
        ))}
      </div>
      <Card>
        <CardHead title="All responses" />
        {total ? (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>Candidate</th><th>Interview</th><th>Relevance</th><th>A/V</th><th>Easy</th><th>AI accuracy</th><th style={{ minWidth: 240 }}>Comments</th><th>Date</th></tr></thead>
            <tbody>{data.feedback.map((f) => (
              <tr key={f.feedback_id} className={f.interview_id ? 'clickable' : ''} onClick={() => f.interview_id && navigate(`/admin/interviews/${f.interview_id}`)}>
                <td><Person name={f.name} sub={`@${f.username}`} /></td>
                <td>{f.interview_id ? <><div>#{f.interview_id}</div><div className="small muted">{f.category}</div></> : '–'}</td>
                <td>{f.relevance}</td><td>{f.av_quality}</td><td>{f.easy_to_use}</td><td>{f.ai_accuracy}</td>
                <td className="text-2">{f.comments || <span className="muted">–</span>}</td>
                <td className="muted nowrap">{fmtDate(f.created_at)}</td>
              </tr>))}
            </tbody>
          </table></div>
        ) : <Empty icon={MessageSquareHeart} title="No feedback yet" />}
      </Card>
    </div>
  );
}
