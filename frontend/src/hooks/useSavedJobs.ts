import { useCallback, useEffect, useState } from "react";
import { listSavedJobIds, saveJob, unsaveJob } from "../services/jobService";

// One shared copy of the saved-job ids, so every list on screen agrees.
let savedIds: Set<number> | null = null;
let loading: Promise<void> | null = null;
const listeners = new Set<() => void>();
const notify = () => listeners.forEach((listener) => listener());

function load() {
  loading ??= listSavedJobIds()
    .then((ids) => {
      savedIds = new Set(ids);
      notify();
    })
    .catch(() => {
      loading = null;
    });
  return loading;
}

/** Forget the cached ids, e.g. after signing out. */
export function resetSavedJobs() {
  savedIds = null;
  loading = null;
}

export function useSavedJobs() {
  const [, rerender] = useState(0);

  useEffect(() => {
    const listener = () => rerender((value) => value + 1);
    listeners.add(listener);
    load();
    return () => {
      listeners.delete(listener);
    };
  }, []);

  const toggle = useCallback(async (jobId: number) => {
    // Let the first load finish, or it would overwrite this click with the older list.
    await load();
    const ids = savedIds ?? new Set<number>();
    const wasSaved = ids.has(jobId);
    // Update the screen immediately; undo if the server says no.
    savedIds = new Set(ids);
    if (wasSaved) savedIds.delete(jobId);
    else savedIds.add(jobId);
    notify();
    try {
      if (wasSaved) await unsaveJob(jobId);
      else await saveJob(jobId);
    } catch {
      savedIds = new Set(ids);
      notify();
    }
  }, []);

  return { isSaved: (jobId: number) => savedIds?.has(jobId) ?? false, toggle };
}
