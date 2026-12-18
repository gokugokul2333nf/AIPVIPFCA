import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from './lib/auth.jsx';
import { Loading } from './components/ui.jsx';
import AppShell from './components/AppShell.jsx';
import Landing from './pages/Landing.jsx';
import Login from './pages/Login.jsx';
import Register from './pages/Register.jsx';
import NotFound from './pages/NotFound.jsx';
import Dashboard from './pages/candidate/Dashboard.jsx';
import StartInterview from './pages/candidate/StartInterview.jsx';
import InterviewRoom from './pages/candidate/InterviewRoom.jsx';
import Submitted from './pages/candidate/Submitted.jsx';
import Results from './pages/candidate/Results.jsx';
import HistoryPage from './pages/candidate/History.jsx';
import Profile from './pages/candidate/Profile.jsx';
import AdminDashboard from './pages/admin/Dashboard.jsx';
import AdminInterviews from './pages/admin/Interviews.jsx';
import AdminInterviewDetail from './pages/admin/InterviewDetail.jsx';
import AdminCandidates from './pages/admin/Candidates.jsx';
import AdminCandidateDetail from './pages/admin/CandidateDetail.jsx';
import AdminQuestions from './pages/admin/Questions.jsx';
import AdminFeedback from './pages/admin/Feedback.jsx';

function Guard({ role, children }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to={role === 'admin' ? '/admin/login' : '/login'} state={{ from: location.pathname }} replace />;
  if (user.role !== role) return <Navigate to={user.role === 'admin' ? '/admin' : '/app'} replace />;
  return children;
}

// Signed-in users never see public pages. The redirect target honours where a guard sent them from
// (`state.from`) and, for a fresh registration, the profile page.
function PublicOnly({ children, next }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Loading />;
  if (user) {
    const home = user.role === 'admin' ? '/admin' : '/app';
    const from = location.state?.from;
    const to = from && from.startsWith(home) ? from : user.role === 'candidate' && next ? next : home;
    return <Navigate to={to} replace />;
  }
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<PublicOnly><Landing /></PublicOnly>} />
      <Route path="/login" element={<PublicOnly><Login role="candidate" /></PublicOnly>} />
      <Route path="/admin/login" element={<PublicOnly><Login role="admin" /></PublicOnly>} />
      <Route path="/register" element={<PublicOnly next="/app/profile"><Register /></PublicOnly>} />

      <Route path="/interview/:id" element={<Guard role="candidate"><InterviewRoom /></Guard>} />

      <Route path="/app" element={<Guard role="candidate"><AppShell /></Guard>}>
        <Route index element={<Dashboard />} />
        <Route path="start" element={<StartInterview />} />
        <Route path="history" element={<HistoryPage />} />
        <Route path="profile" element={<Profile />} />
        <Route path="submitted/:id" element={<Submitted />} />
        <Route path="results/:id" element={<Results />} />
      </Route>

      <Route path="/admin" element={<Guard role="admin"><AppShell admin /></Guard>}>
        <Route index element={<AdminDashboard />} />
        <Route path="interviews" element={<AdminInterviews />} />
        <Route path="selected" element={<AdminInterviews preset="selected" />} />
        <Route path="interviews/:id" element={<AdminInterviewDetail />} />
        <Route path="candidates" element={<AdminCandidates />} />
        <Route path="candidates/:id" element={<AdminCandidateDetail />} />
        <Route path="questions" element={<AdminQuestions />} />
        <Route path="feedback" element={<AdminFeedback />} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
