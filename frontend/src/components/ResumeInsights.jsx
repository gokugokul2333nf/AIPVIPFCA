import {
  AlertTriangle, ArrowRight, Award, Briefcase, CheckCircle2, Cpu, FileSearch, GraduationCap, HelpCircle, Lightbulb,
  Link2, MapPin, RefreshCw, Sparkles, Target, Wand2,
} from 'lucide-react';
import { Alert, Badge, Button, Card, CardHead, Meter } from './ui.jsx';
import { ScoreRing } from './charts.jsx';
import { fmtDate, fmtScore, tone } from '../lib/format.js';
import { domainMeta } from '../lib/domains.js';

function Block({ icon: Icon, title, children }) {
  return (
    <div className="stack-sm">
      <div className="row-sm label" style={{ color: 'var(--text-2)' }}><Icon size={14} />{title}</div>
      {children}
    </div>
  );
}

function List({ items, icon: Icon, color }) {
  return <ul className="list-check">{items.map((s) => <li key={s}><Icon style={{ color }} />{s}</li>)}</ul>;
}

/** Compact summary for the admin decision panel. */
export function ResumeSnapshot({ analysis, domain }) {
  if (!analysis || analysis.error) return null;
  const fit = analysis.domain_fit?.[domain]?.score;
  const ai = analysis.ai?.status === 'ok' ? analysis.ai : null;
  return (
    <div className="panel-soft stack-sm small">
      <div className="row between"><b className="row-sm"><FileSearch size={14} />Resume</b>{fit != null && <span>Fit for this domain <b>{Math.round(fit)}</b></span>}</div>
      <div className="text-2">{analysis.experience.level} · {analysis.experience.years}y · {analysis.education.highest || 'education n/a'}</div>
      {ai?.red_flags?.length > 0 && <div className="row-sm" style={{ color: 'var(--warn)' }}><AlertTriangle size={14} />{ai.red_flags.length} red flag{ai.red_flags.length > 1 ? 's' : ''} — see full profile</div>}
    </div>
  );
}

/**
 * Full resume analysis: local spaCy/NumPy parsing plus the optional OpenRouter open-model review.
 * `performance` ({domain: avgScore}) adds a resume-vs-interview comparison for recruiters.
 */
export default function ResumeInsights({ analysis, analysedAt, admin, onReanalyse, reanalysing, onApply, onStart, performance }) {
  if (!analysis) return null;
  const action = onReanalyse && <Button size="sm" variant="ghost" icon={RefreshCw} loading={reanalysing} onClick={onReanalyse}>Re-analyse</Button>;
  if (analysis.error) {
    return (
      <Card>
        <CardHead title="Resume insights" action={action} />
        <div className="card-body"><Alert tone="bad" icon={AlertTriangle}>{analysis.error}</Alert></div>
      </Card>
    );
  }
  const ai = analysis.ai?.status === 'ok' ? analysis.ai : null;
  const exp = analysis.experience;
  const fit = Object.entries(analysis.domain_fit || {}).sort((a, b) => b[1].score - a[1].score);
  const best = analysis.suggested_domain;
  const BestIcon = best ? domainMeta(best).icon : Target;
  const engine = ai ? `spaCy + ${ai.model} (OpenRouter)` : 'spaCy (local)';

  return (
    <Card>
      <CardHead title={<span className="row-sm"><Sparkles size={17} style={{ color: 'var(--brand)' }} />Resume insights</span>}
        sub={`Analysed with ${engine}${analysedAt ? ` · ${fmtDate(analysedAt, true)}` : ''}`} action={action} />
      <div className="card-body stack-lg">
        {analysis.ai?.status === 'error' && <Alert tone="warn" icon={AlertTriangle}>{analysis.ai.message}</Alert>}

        <div className="row wrap" style={{ alignItems: 'center', gap: 20 }}>
          <ScoreRing value={analysis.quality} size={92} stroke={9} label="resume" />
          <div className="grow stack-sm" style={{ minWidth: 260 }}>
            <p style={{ fontSize: 15.5, fontWeight: 500 }}>{ai?.headline || analysis.headline}</p>
            <div className="row wrap" style={{ gap: 6 }}>
              <Badge tone="brand" icon={Briefcase}>{exp.level}</Badge>
              <Badge>{exp.years > 0 ? `${exp.years} yrs experience` : 'No paid experience listed'}</Badge>
              {analysis.education.highest && <Badge icon={GraduationCap}>{analysis.education.highest}{analysis.education.score ? ` · ${analysis.education.score}` : ''}</Badge>}
              {ai?.current_role && <Badge>{ai.current_role}</Badge>}
              {analysis.locations?.[0] && <Badge icon={MapPin}>{analysis.locations[0]}</Badge>}
            </div>
          </div>
          {onApply && <Button variant="primary" icon={Wand2} onClick={onApply}>Fill profile from resume</Button>}
        </div>

        <div className="grid g2" style={{ alignItems: 'start', gap: 28 }}>
          <div className="stack">
            <Block icon={Cpu} title={`Skills found (${analysis.skills.length})`}>
              <div className="tags">
                {analysis.skills.map((s) => <span key={s} className="tag">{s}</span>)}
                {(analysis.other_skills || []).map((s) => <span key={s} className="tag" style={{ opacity: .7 }} title="Found by the AI review">{s}</span>)}
                {!analysis.skills.length && <span className="muted small">No recognised skills — add a Skills section.</span>}
              </div>
            </Block>
            {(ai?.experience?.length > 0 || exp.organisations.length > 0) && (
              <Block icon={Briefcase} title="Experience">
                {ai?.experience?.length ? (
                  <div className="stack-sm">
                    {ai.experience.map((e, i) => (
                      <div key={i} className="small">
                        <b>{e.title}</b>{e.company && <> · {e.company}</>}{e.period && <span className="muted"> · {e.period}</span>}
                        {e.highlight && <div className="text-2">{e.highlight}</div>}
                      </div>
                    ))}
                  </div>
                ) : <div className="small text-2">{exp.organisations.join(' · ')}</div>}
              </Block>
            )}
            {analysis.education.entries.length > 0 && (
              <Block icon={GraduationCap} title="Education">
                <div className="stack-sm small text-2">{analysis.education.entries.map((e) => <div key={e}>{e}</div>)}</div>
              </Block>
            )}
            {analysis.certifications.length > 0 && (
              <Block icon={Award} title="Certifications">
                <div className="stack-sm small text-2">{analysis.certifications.map((e) => <div key={e}>{e}</div>)}</div>
              </Block>
            )}
            {(analysis.links.length > 0 || analysis.email) && (
              <Block icon={Link2} title="Contact & links">
                <div className="small text-2 stack-sm">
                  <div>{[analysis.email, analysis.phone].filter(Boolean).join(' · ')}</div>
                  {analysis.links.map((l) => <a key={l} href={`https://${l}`} target="_blank" rel="noreferrer noopener">{l}</a>)}
                </div>
              </Block>
            )}
          </div>

          <div className="stack">
            <Block icon={Target} title="Fit by interview domain">
              <div className="stack-sm">
                {fit.map(([d, v]) => (
                  <Meter key={d} label={<span className="row-sm">{d}{d === best && <Badge tone="good">Best match</Badge>}</span>} value={v.score}
                    right={performance?.[d] != null ? <span className="small">{Math.round(v.score)} <span className="muted">· interview {fmtScore(performance[d])}</span></span> : undefined} />
                ))}
              </div>
              {performance && Object.keys(performance).length > 0 && (
                <p className="small muted">“interview” is the candidate’s average score in that domain, to compare what the resume claims with how they actually performed.</p>
              )}
            </Block>
            {(ai?.domain_reason || best) && (
              <div className="panel-soft row" style={{ alignItems: 'flex-start' }}>
                <BestIcon size={18} style={{ color: 'var(--brand)', flex: 'none', marginTop: 2 }} />
                <div className="small grow">
                  <b>Suggested first interview: {best}</b>
                  {ai?.recommended_domain && ai.recommended_domain !== best && <> (the AI review suggests {ai.recommended_domain})</>}
                  {ai?.domain_reason && <div className="text-2" style={{ marginTop: 2 }}>{ai.domain_reason}</div>}
                </div>
              </div>
            )}
            {onStart && best && <Button variant="secondary" iconRight={ArrowRight} onClick={() => onStart(best)}>Practise {best}</Button>}
          </div>
        </div>

        {ai && (
          <div className="grid g3" style={{ alignItems: 'start', gap: 24 }}>
            <Block icon={CheckCircle2} title="Strengths"><List items={ai.strengths} icon={CheckCircle2} color="var(--good)" /></Block>
            <Block icon={Target} title="Gaps to work on"><List items={ai.gaps} icon={Target} color="var(--brand)" /></Block>
            <Block icon={AlertTriangle} title={admin ? 'Red flags' : 'Things a recruiter may ask about'}>
              {ai.red_flags.length ? <List items={ai.red_flags} icon={AlertTriangle} color="var(--warn)" /> : <p className="small muted">None spotted.</p>}
            </Block>
          </div>
        )}

        {ai && (ai.interview_focus.length > 0 || ai.suggested_questions.length > 0) && (
          <div className="grid g2" style={{ alignItems: 'start', gap: 28 }}>
            <Block icon={Lightbulb} title={admin ? 'Probe in the interview' : 'Topics you’ll likely be asked about'}>
              <div className="tags">{ai.interview_focus.map((t) => <span key={t} className="tag">{t}</span>)}</div>
            </Block>
            <Block icon={HelpCircle} title="Questions tailored to this resume">
              <ol className="small text-2" style={{ paddingLeft: 18, display: 'grid', gap: 6 }}>{ai.suggested_questions.map((q) => <li key={q}>{q}</li>)}</ol>
            </Block>
          </div>
        )}

        {!admin && analysis.tips.length > 0 && (
          <Block icon={Wand2} title={`Improve your resume (score ${analysis.quality}/100)`}>
            <List items={analysis.tips} icon={Lightbulb} color={`var(--${tone(analysis.quality) === 'bad' ? 'bad' : 'warn'})`} />
          </Block>
        )}
      </div>
    </Card>
  );
}
