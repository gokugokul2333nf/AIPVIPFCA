import { useParams } from 'react-router-dom';
import { Printer, RotateCcw } from 'lucide-react';
import { Button, ErrorState, Loading, PageHead } from '../../components/ui.jsx';
import Report from '../../components/Report.jsx';
import { useApi, useTitle } from '../../lib/hooks.js';

export default function Results() {
  const { id } = useParams();
  useTitle('Results');
  const { data, error, loading, reload } = useApi(`/api/interviews/${id}/report`);
  if (loading) return <Loading />;
  if (error) return <ErrorState error={error} onRetry={reload} />;
  return (
    <div className="stack-lg">
      <PageHead title="Your scorecard" sub={`Interview #${id}`}
        actions={<>
          <Button variant="secondary" icon={Printer} onClick={() => window.print()} className="no-print">Print</Button>
          <Button to="/app/start" variant="primary" icon={RotateCcw} className="no-print">Practise again</Button>
        </>} />
      <Report data={data} />
    </div>
  );
}
