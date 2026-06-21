import { useCallback, useState } from "react";

// Tiny async-action hook: tracks data/loading/error for a single API call.
export function useAction<T = any>(fn: (...args: any[]) => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(
    async (...args: any[]) => {
      setLoading(true);
      setError(null);
      try {
        const d = await fn(...args);
        setData(d);
        return d;
      } catch (e: any) {
        setError(e?.message ?? String(e));
        return null;
      } finally {
        setLoading(false);
      }
    },
    [fn],
  );

  return { data, loading, error, run, setData };
}
