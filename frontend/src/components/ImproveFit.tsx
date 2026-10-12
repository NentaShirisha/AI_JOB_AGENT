import { useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { getImproveInfo, markSkillLearned, type ImproveInfo, type JobMatch } from "../services/jobService";

const points = (value: string) => Math.round(Number(value) * 10) / 10;

/** Missing skills for one job, the fit each would add, where to learn it, and "I've learned this". */
export default function ImproveFit({ matchId, onUpdated }: { matchId: number; onUpdated: (match: JobMatch) => void }) {
  const [info, setInfo] = useState<ImproveInfo | null>(null);
  const [adding, setAdding] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getImproveInfo(matchId)
      .then(setInfo)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Couldn't load suggestions."));
  }, [matchId]);

  async function learned(skill: string) {
    setAdding(skill);
    setError(null);
    try {
      const result = await markSkillLearned(matchId, skill);
      setInfo(result.improve);
      onUpdated(result.match);
      setMessage(`Added ${skill} to your skills. Your fit for this job is now ${Math.round(Number(result.match.overall_score))}%.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't add the skill. Please try again.");
    } finally {
      setAdding(null);
    }
  }

  if (error && !info) return <p className="notice notice-error mt-4">{error}</p>;
  if (!info) return <p className="mt-4 text-sm text-muted">Loading suggestions…</p>;

  return (
    <div className="mt-4 rounded border border-line bg-paper/60 p-4">
      {info.missing.length === 0 ? (
        <p className="text-sm">You already have every skill this job lists.</p>
      ) : (
        <>
          <p className="text-sm">
            Learn these to raise your fit from <strong>{Math.round(Number(info.current_score))}%</strong> to up to{" "}
            <strong>{Math.round(Number(info.potential_score))}%</strong>.
          </p>
          <ul className="mt-3 divide-y divide-line">
            {info.missing.map((item) => (
              <li key={item.skill} className="py-3 first:pt-1 last:pb-0">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="text-sm font-medium">
                    {item.skill} <span className="font-normal text-accent">+{points(item.gain)}% fit</span>
                  </p>
                  <button type="button" onClick={() => learned(item.skill)} disabled={adding !== null} className="btn btn-ghost btn-sm -mr-2">
                    {adding === item.skill ? "Adding…" : "I've learned this, add to my skills"}
                  </button>
                </div>
                <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-[13px]">
                  {item.resources.map((resource) => (
                    <a key={resource.name} href={resource.url} target="_blank" rel="noreferrer" className="link font-normal">
                      {resource.name}
                      {resource.free && <span className="ml-1 text-xs text-faint">free</span>} ↗
                    </a>
                  ))}
                </div>
              </li>
            ))}
          </ul>
        </>
      )}
      {message && <p className="notice notice-success mt-3">{message}</p>}
      {error && <p className="notice notice-error mt-3">{error}</p>}
    </div>
  );
}
