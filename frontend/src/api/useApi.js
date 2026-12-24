import { useCallback, useEffect, useState } from 'react';
import { request } from './client';

export function useApi(path, adapt) {
  const [state, set] = useState({ data: null, error: '' });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    set({ data: null, error: '' });
    request(path)
      .then(r => adapt(r.data))
      .then(data => live && set({ data, error: '' }))
      .catch(e => live && set({ data: null, error: e.message }));
    return () => { live = false; };
  }, [path, adapt, attempt]);
  return { ...state, retry: useCallback(() => setAttempt(a => a + 1), []) };
}
