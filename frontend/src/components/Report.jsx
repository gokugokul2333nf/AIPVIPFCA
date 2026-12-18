import { useState } from 'react';
import { AlertTriangle, Check, CheckCircle2, ChevronDown, Clock, Lightbulb, Target, X, Gauge } from 'lucide-react';
import { Badge, Card, CardHead, Meter, ScorePill } from './ui.jsx';
import { ScoreRing } from './charts.jsx';
import { cap, decisionTone, fmtDate } from '../lib/format.js';
import { domainMeta } from '../lib/domains.js';

function QuestionItem({ q, index, mode, defaultOpen }) {
  const [showModel, setShowModel] = useState(false);
  return (
    <details className="q-item" open={defaultOpen}>
      <summary>
        <span className="q-num">{index + 1}</span>
        <span className="grow" style={{ fontWeight: 600 }}>{q.question_text}</span>
        {!q.answer_text && <Badge tone="bad">Unanswered</Badge>}
        <ScorePill value={q.score} />
        <ChevronDown size={18} className="q-chev" />
      </summary>
      <div className="q-body">
        <div className="grid g3"><Meter label="Content" value={q.content} /><Meter label="Clarity" value={q.clarity} /><Meter label="Confidence" value={q.confidence} /></div>
        <div className="stack-sm">
          <div className="row between">
            <span className="label">Your answer</span>
            <span className="row-sm small muted">
              {q.time_taken != null && <><Clock size={13} />{q.time_taken}s</>}
              {mode === 'video' && q.self_confidence != null && <><Gauge size={13} style={{ marginLeft: 8 }} />self-rated {q.self_confidence}/10</>}
            </span>
          </div>
          <div className="answer-text">{q.answer_text || <span className="muted">No answer was given.</span>}</div>
        </div>
        {q.has_video && q.answer_id && (
          <video controls preload="none" style={{ width: '100%', maxWidth: 440, borderRadius: 12, background: '#000' }} src={`/files/video/${q.answer_id}`} />
        )}
        {(q.matched.length > 0 || q.missed.length > 0) && (
          <div className="stack-sm">
            <span className="label">Key concepts</span>
            <div className="tags">
              {q.matched.map((k) => <span key={k} className="kw hit"><Check />{k}</span>)}
              {q.missed.map((k) => <span key={k} className="kw miss"><X />{k}</span>)}
            </div>
          </div>
        )}
        <div className="panel-soft row" style={{ alignItems: 'flex-start' }}>
          <Lightbulb size={18} style={{ color: 'var(--warn)', flex: 'none', marginTop: 2 }} />
          <div><b>AI feedback.</b> {q.feedback}</div>
        </div>
        {q.ideal_answer && (
          <div>
            <button type="button" className="btn ghost sm" onClick={() => setShowModel((s) => !s)}>{showModel ? 'Hide' : 'Show'} model answer</button>
            {showModel && <p className="text-2" style={{ marginTop: 8 }}>{q.ideal_answer}</p>}
          </div>
        )}
      </div>
    </details>
  );
}

export default function Report({ data, aside }) {
  const { interview, result, questions } = data;
  const M = domainMeta(interview.category);
  const answered = questions.filter((q) => q.answer_text).length;
  const strengths = (result.strengths || '').split('\n').filter(Boolean);
  const improvements = (result.improvements || '').split('\n').filter(Boolean);
  const pass = result.result_status === 'Pass';
  const best = [...questions].sort((a, b) => (b.score ?? 0) - (a.score ?? 0))[0];

  const insights = (
    <>
          <Card>
            <CardHead title="Strengths" />
            <div className="card-body">
              <ul className="list-check">{strengths.map((s) => <li key={s}><CheckCircle2 style={{ color: 'var(--good)' }} />{s}</li>)}</ul>
              {best?.score > 0 && <p className="small muted" style={{ marginTop: 14 }}>Best answer: Q{questions.indexOf(best) + 1} ({Math.round(best.score)}).</p>}
            </div>
          </Card>
          <Card>
            <CardHead title="Focus areas" />
            <div className="card-body">
              {improvements.length ? (
                <ul className="list-check">{improvements.map((s) => <li key={s}><Target style={{ color: 'var(--brand)' }} />{s}</li>)}</ul>
              ) : <p className="text-2">Nothing major — try a harder difficulty next.</p>}
            </div>
          </Card>
    </>
  );

  return (
    <div className="stack-lg">
      <Card className="score-hero">
        <ScoreRing value={result.total_score} size={168} stroke={14} label="out of 100" />
        <div className="stack">
          <div className="row wrap">
            <Badge tone={pass ? 'good' : 'bad'} icon={pass ? CheckCircle2 : AlertTriangle}>{pass ? 'Passed' : 'Below pass mark'}</Badge>
            {interview.decision !== 'pending' && <Badge tone={decisionTone[interview.decision]}>Recruiter: {cap(interview.decision)}</Badge>}
            {interview.warnings > 0 && <Badge tone="warn" icon={AlertTriangle}>{interview.warnings} proctoring warning{interview.warnings > 1 ? 's' : ''}</Badge>}
          </div>
          <div className="row">
            <span className={`kpi-icon tone-${M.tone}`} style={{ width: 40, height: 40 }}><M.icon size={20} /></span>
            <div>
              <h2>{interview.category}</h2>
              <div className="muted small">{interview.difficulty} · {cap(interview.mode)} interview · {fmtDate(interview.interview_date, true)} · {answered}/{questions.length} answered</div>
            </div>
          </div>
          <p className="text-2" style={{ maxWidth: 620 }}>{result.remarks}</p>
          <div className="grid g3" style={{ maxWidth: 620 }}>
            <Meter label="Content quality" value={result.content} />
            <Meter label="Clarity" value={result.clarity} />
            <Meter label="Confidence" value={result.confidence} />
          </div>
        </div>
      </Card>

      {aside ? (
        <div className="grid g-main" style={{ alignItems: 'start' }}><div className="stack">{insights}</div>{aside}</div>
      ) : (
        <div className="grid g2" style={{ alignItems: 'start' }}>{insights}</div>
      )}

      <div className="stack">
        <div className="row between"><h2>Question by question</h2><span className="muted small">Click a question to expand</span></div>
        {questions.map((q, i) => <QuestionItem key={q.question_id} q={q} index={i} mode={interview.mode} defaultOpen={i === 0} />)}
      </div>
    </div>
  );
}
