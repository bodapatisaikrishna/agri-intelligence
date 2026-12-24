import { useCallback, useEffect, useState } from "react";

// Loads data on mount and whenever `key` changes. Ignores replies that arrive
// after the key has changed, so a slow old reply never replaces a newer one.
export function useLoad<T = any>(key: string, fn: () => Promise<T>) {
  const [state, setState] = useState<{ data: T | null; loading: boolean; error: string | null }>(
    { data: null, loading: true, error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let current = true;
    setState({ data: null, loading: true, error: null });
    fn().then(
      (data) => current && setState({ data, loading: false, error: null }),
      (e) => current && setState({ data: null, loading: false, error: e?.message ?? String(e) }),
    );
    return () => { current = false; };
    // `fn` is a new function each render; `key` says when its inputs changed.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, attempt]);

  return { ...state, reload: useCallback(() => setAttempt((n) => n + 1), []) };
}
