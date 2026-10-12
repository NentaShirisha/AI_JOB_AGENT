import { useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { getImproveInfo, type ImproveInfo } from "../services/jobService";

/** Skills to learn for one job, each with links to learning platforms. */
export default function ImproveFit({ matchId }: { matchId: number }) {
  const [info, setInfo] = useState<ImproveInfo | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getImproveInfo(matchId)
      .then(setInfo)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Couldn't load learning links."));
  }, [matchId]);

  if (error) return <p className="notice notice-error mt-4">{error}</p>;
  if (!info) return <p className="mt-4 text-sm text-muted">Loading…</p>;

  return (
    <div className="mt-4 rounded border border-line bg-paper/60 p-4">
      <p className="text-sm text-muted">
        {info.missing ? "Skills this job asks for that aren't in your resume yet:" : "Brush up on the skills this job asks for:"}
      </p>
      <ul className="mt-2 divide-y divide-line">
        {info.skills.map((item) => (
          <li key={item.skill} className="py-2.5 last:pb-0">
            <p className="text-sm font-medium">{item.skill}</p>
            <div className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-[13px]">
              {item.resources.map((resource) => (
                <a key={resource.name} href={resource.url} target="_blank" rel="noreferrer" className="link font-normal">
                  {resource.name} ↗
                </a>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
