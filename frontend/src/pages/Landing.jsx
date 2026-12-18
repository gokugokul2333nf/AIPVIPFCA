import {
  ArrowRight, BarChart3, BrainCircuit, CheckCircle2, MessageSquareText, ShieldCheck, Timer, Video, Mic, Sparkles,
} from 'lucide-react';
import { Brand } from '../components/AppShell.jsx';
import { Button, Card } from '../components/ui.jsx';
import { useTitle } from '../lib/hooks.js';

const FEATURES = [
  { icon: Video, tone: 'brand', title: 'Virtual interview', text: 'Domain-specific questions by difficulty. Answer by typing, speaking or on camera — anytime, anywhere.' },
  { icon: BrainCircuit, tone: 'ok', title: 'AI evaluation', text: 'Every answer is scored on clarity, content quality and confidence with the same unbiased standard.' },
  { icon: MessageSquareText, tone: 'good', title: 'Instant feedback', text: 'Strengths, improvement areas, missed key concepts and a model answer for every question.' },
  { icon: BarChart3, tone: 'warn', title: 'Performance tracking', text: 'Watch your scores trend up across sessions and see which skill to work on next.' },
];

function HeroMock() {
  return (
    <div className="mock" aria-hidden>
      <div className="mock-bar"><i /><i /><i /></div>
      <div className="mock-split">
        <div className="mock-tile" style={{ display: 'grid', placeItems: 'center', aspectRatio: '1 / 1', background: 'radial-gradient(circle at 50% 45%, #2b2d6a, #12142a 70%)' }}>
          <div className="orb speaking" style={{ width: 90, height: 90 }} />
        </div>
        <div className="mock-tile stack-sm" style={{ justifyContent: 'space-between' }}>
          <div className="row between"><span className="room-pill good"><Mic size={13} /> Listening</span><span className="room-pill"><Timer size={13} /> 01:24</span></div>
          <div style={{ fontSize: 12.5, color: '#8b8bff', fontWeight: 700, letterSpacing: '.1em' }}>QUESTION 3 OF 10</div>
          <div style={{ fontFamily: 'var(--display)', fontSize: 17, lineHeight: 1.3 }}>How does a REST API differ from WebSockets?</div>
          <div style={{ height: 6, borderRadius: 99, background: '#2a2e52' }}><div style={{ width: '30%', height: '100%', borderRadius: 99, background: 'var(--grad)' }} /></div>
        </div>
      </div>
      <div className="mock-tile" style={{ marginTop: 12 }}>
        <div className="row between" style={{ marginBottom: 10 }}><b style={{ fontSize: 13 }}>Live evaluation</b><span className="room-pill good">Pass · 82</span></div>
        {[['Content quality', 86, '#22c58a'], ['Clarity', 78, '#38b6f0'], ['Confidence', 81, '#a78bfa']].map(([l, v, c]) => (
          <div key={l} style={{ marginBottom: 8 }}>
            <div className="row between" style={{ fontSize: 12, color: '#a8acc8' }}><span>{l}</span><b style={{ color: '#fff' }}>{v}</b></div>
            <div style={{ height: 6, borderRadius: 99, background: '#2a2e52', marginTop: 4 }}><div style={{ width: `${v}%`, height: '100%', borderRadius: 99, background: c }} /></div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Landing() {
  useTitle('');
  return (
    <div className="public">
      <div className="hero">
        <div className="hero-glow" /><div className="hero-grid" />
        <nav className="public-nav" style={{ position: 'relative' }}>
          <Brand />
          <div className="links">
            <Button to="/admin/login" variant="glass" size="sm" icon={ShieldCheck}>Admin</Button>
            <Button to="/login" variant="glass" size="sm">Log in</Button>
            <Button to="/register" variant="primary" size="sm">Get started</Button>
          </div>
        </nav>
        <div className="hero-inner">
          <div>
            <span className="eyebrow"><b>NEW</b> Video interviews with an AI interviewer</span>
            <h1>Ace your next interview with an <span className="grad-text">AI that coaches you</span></h1>
            <p className="lead">Practise realistic, timed interviews by text or video. Get instant, unbiased scores on clarity, content and confidence — plus feedback that tells you exactly what to fix.</p>
            <div className="row wrap" style={{ marginTop: 28, gap: 12 }}>
              <Button to="/register" variant="primary" size="lg" iconRight={ArrowRight}>Start practising free</Button>
              <Button to="/login" variant="glass" size="lg">I have an account</Button>
            </div>
            <div className="hero-stats">
              <div><b>60+</b><span>curated questions</span></div>
              <div><b>5</b><span>domains</span></div>
              <div><b>3</b><span>scoring dimensions</span></div>
            </div>
          </div>
          <HeroMock />
        </div>
      </div>

      <div className="section-light">
        <section className="section">
          <div className="section-head">
            <span className="kicker">Platform modules</span>
            <h2>Everything you need to interview with confidence</h2>
            <p>Four modules work together: the interview itself, AI evaluation, personalised feedback and progress tracking.</p>
          </div>
          <div className="grid g4">
            {FEATURES.map(({ icon: Icon, tone, title, text }) => (
              <Card key={title} className="feature" hover>
                <div className={`ico tone-${tone}`}><Icon size={22} /></div>
                <h3>{title}</h3>
                <p>{text}</p>
              </Card>
            ))}
          </div>
        </section>

        <section className="section" style={{ paddingTop: 0 }}>
          <div className="grid g2" style={{ alignItems: 'center', gap: 48 }}>
            <div>
              <span className="kicker">How it works</span>
              <h2 style={{ fontSize: 34, margin: '10px 0 14px' }}>From sign-up to scorecard in four steps</h2>
              <p className="text-2" style={{ fontSize: 16 }}>Built for candidates who want honest practice and recruiters who want consistent, comparable assessments.</p>
              <ul className="list-check" style={{ marginTop: 24 }}>
                {['Proctored sessions: fullscreen with tab-switch warnings', 'Read-aloud questions and voice typing', 'Recruiters review answers, recordings and select candidates'].map((t) => (
                  <li key={t}><CheckCircle2 style={{ color: 'var(--good)' }} />{t}</li>
                ))}
              </ul>
            </div>
            <div className="grid g2 steps">
              {[['Create your account', 'Register and add your profile, skills and resume.'],
                ['Pick your interview', 'Choose a domain, difficulty and text or video mode.'],
                ['Answer 10 questions', 'Two minutes each, with hints, voice input and autosave.'],
                ['Get your scorecard', 'Scores, feedback and model answers — then try again.']].map(([t, d]) => (
                <div className="step" key={t}><h3 style={{ marginBottom: 6 }}>{t}</h3><p className="text-2">{d}</p></div>
              ))}
            </div>
          </div>
        </section>

        <section className="section" style={{ paddingTop: 0 }}>
          <div className="cta-band">
            <div>
              <div className="row-sm" style={{ opacity: .85 }}><Sparkles size={16} /> Free to use</div>
              <h2 style={{ fontSize: 30, marginTop: 6 }}>Your next interview starts here.</h2>
            </div>
            <Button to="/register" variant="secondary" size="lg" iconRight={ArrowRight}>Create free account</Button>
          </div>
        </section>
        <div className="footer">AI-Powered Virtual Interview Platform for Candidate Assessment · React · Flask · SQLite</div>
      </div>
    </div>
  );
}
