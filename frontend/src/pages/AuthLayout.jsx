import { BarChart3, BrainCircuit, ShieldCheck } from 'lucide-react';
import { Brand } from '../components/AppShell.jsx';

export default function AuthLayout({ children, admin }) {
  return (
    <div className="auth">
      <div className="auth-art">
        <div className="hero-glow" /><div className="hero-grid" />
        <Brand />
        <div>
          <p className="auth-quote">
            {admin
              ? 'Review every candidate against the same standard — scores, answers and recordings in one place.'
              : '“The feedback after each mock interview showed me exactly which concepts I kept missing.”'}
          </p>
          <div className="stack-sm" style={{ marginTop: 28, color: '#a8acc8' }}>
            {(admin
              ? [[ShieldCheck, 'Priority-based admin roles'], [BarChart3, 'Live performance analytics'], [BrainCircuit, 'Consistent AI scoring']]
              : [[BrainCircuit, 'Scored on clarity, content and confidence'], [BarChart3, 'Progress tracked across sessions'], [ShieldCheck, 'Proctored, realistic sessions']]
            ).map(([Icon, t]) => <div key={t} className="row"><Icon size={18} style={{ color: '#a5b4fc' }} />{t}</div>)}
          </div>
        </div>
        <div className="small" style={{ color: '#5f6488' }}>AI-Powered Virtual Interview Platform for Candidate Assessment</div>
      </div>
      <div className="auth-form"><div className="auth-box">{children}</div></div>
    </div>
  );
}
