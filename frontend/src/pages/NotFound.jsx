import { Compass } from 'lucide-react';
import { Button, Empty } from '../components/ui.jsx';
import { useAuth } from '../lib/auth.jsx';

export default function NotFound() {
  const { user } = useAuth();
  const home = user ? (user.role === 'admin' ? '/admin' : '/app') : '/';
  return (
    <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center' }}>
      <Empty icon={Compass} title="Page not found" action={<Button to={home} variant="primary">Go home</Button>}>
        That page doesn’t exist or has moved.
      </Empty>
    </div>
  );
}
