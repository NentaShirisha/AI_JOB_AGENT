import { useEffect, useState } from "react";

/** True once `active` has lasted longer than `delayMs`, e.g. to explain a slow first request. */
export function useSlowNotice(active: boolean, delayMs = 3000) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    if (!active) {
      setSlow(false);
      return;
    }
    const timer = window.setTimeout(() => setSlow(true), delayMs);
    return () => window.clearTimeout(timer);
  }, [active, delayMs]);
  return slow;
}
