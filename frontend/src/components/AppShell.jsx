import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, PlayCircle, History, UserRound, LogOut, Menu, ClipboardList, BadgeCheck,
  Users, HelpCircle, MessageSquareHeart, Sparkles, Mic,
} from 'lucide-react';
import { useAuth } from '../lib/auth.jsx';
import { Avatar, Button } from './ui.jsx';

const CANDIDATE_NAV = [
  { to: '/app', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/app/start', label: 'New interview', icon: PlayCircle },
  { to: '/app/history', label: 'History', icon: History },
  { to: '/app/profile', label: 'Profile', icon: UserRound },
];
const ADMIN_NAV = [
  { to: '/admin', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/admin/interviews', label: 'Interviews', icon: ClipboardList },
  { to: '/admin/selected', label: 'Selected', icon: BadgeCheck },
  { to: '/admin/candidates', label: 'Candidates', icon: Users },
  { to: '/admin/questions', label: 'Question bank', icon: HelpCircle },
  { to: '/admin/feedback', label: 'Feedback', icon: MessageSquareHeart },
];

export function Brand({ to = '/' }) {
  return (
    <NavLink to={to} className="brand">
      <span className="brand-mark"><Mic size={18} /></span>
      <span><div className="brand-name">AI Virtual Interviewer</div><div className="brand-sub">Candidate assessment</div></span>
    </NavLink>
  );
}

export default function AppShell({ admin }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  useEffect(() => setOpen(false), [location.pathname]);
  const nav = admin ? ADMIN_NAV : CANDIDATE_NAV;

  const doLogout = async () => {
    await logout();
    navigate(admin ? '/admin/login' : '/login');
  };

  return (
    <div className="shell">
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <Brand to={admin ? '/admin' : '/app'} />
        <div className="nav-label">{admin ? 'Administration' : 'Workspace'}</div>
        <nav className="stack-sm" style={{ gap: 2 }}>
          {nav.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Icon />{label}
            </NavLink>
          ))}
        </nav>
        {!admin && (
          <div className="sidebar-cta">
            <div className="row-sm" style={{ color: '#fff', fontWeight: 600 }}><Sparkles size={16} /> Practice makes perfect</div>
            <p>A 10-question mock interview takes about 15 minutes.</p>
            <Button to="/app/start" variant="primary" size="sm" block>Start now</Button>
          </div>
        )}
        <div className="sidebar-foot">
          <div className="user-chip">
            <Avatar name={user?.name} />
            <div className="grow">
              <div className="name">{user?.name}</div>
              <div className="role">{admin ? `Admin · priority ${user?.priority}` : `@${user?.username}`}</div>
            </div>
            <button className="icon-btn" onClick={doLogout} title="Log out" aria-label="Log out"><LogOut size={17} /></button>
          </div>
        </div>
      </aside>
      <div className={`scrim ${open ? 'open' : ''}`} onClick={() => setOpen(false)} />
      <div className="main">
        <header className="topbar no-print">
          <button className="icon-btn light menu-toggle" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <span className="crumb">{admin ? 'Admin console' : 'Candidate workspace'}</span>
          <div className="grow" />
          {!admin && <Button to="/app/start" variant="primary" size="sm" icon={PlayCircle}>New interview</Button>}
          {admin && <span className="badge brand">Priority {user?.priority} · {user?.username}</span>}
        </header>
        <main className="page"><Outlet /></main>
      </div>
    </div>
  );
}
