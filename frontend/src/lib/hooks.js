import { useCallback, useEffect, useState } from 'react';
import { api } from './api.js';

/** Load JSON from the API. Returns { data, error, loading, reload, setData }. */
export function useApi(url, deps = []) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const load = useCallback(async () => {
    if (!url) return;
    setState((s) => ({ ...s, loading: true, error: null }));
    try {
      const data = await api.get(url);
      setState({ data, error: null, loading: false });
    } catch (error) {
      setState({ data: null, error, loading: false });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url, ...deps]);
  useEffect(() => { load(); }, [load]);
  const setData = (fn) => setState((s) => ({ ...s, data: typeof fn === 'function' ? fn(s.data) : fn }));
  return { ...state, reload: load, setData };
}

export function useTitle(title) {
  useEffect(() => { document.title = title ? `${title} · AI Virtual Interviewer` : 'AI Virtual Interviewer'; }, [title]);
}
