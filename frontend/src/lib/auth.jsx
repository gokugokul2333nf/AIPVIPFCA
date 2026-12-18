import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, setCsrf } from './api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [state, setState] = useState({ loading: true, user: null, meta: null });

  const refresh = useCallback(async () => {
    const s = await api.get('/api/session');
    setCsrf(s.csrf);
    setState({ loading: false, user: s.user, meta: s });
    return s.user;
  }, []);

  useEffect(() => { refresh().catch(() => setState((st) => ({ ...st, loading: false }))); }, [refresh]);

  const login = async (username, password, role) => {
    const { user } = await api.post('/api/auth/login', { username, password, role });
    await refresh();
    return user;
  };
  const register = async (data) => {
    const { user } = await api.post('/api/auth/register', data);
    await refresh();
    return user;
  };
  const logout = async () => {
    await api.post('/api/auth/logout');
    await refresh();
  };

  return (
    <AuthContext.Provider value={{ ...state, refresh, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
