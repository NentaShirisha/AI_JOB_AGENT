import { useState } from "react";
import { Link } from "react-router-dom";
import ImproveFit from "./ImproveFit";
import { useSavedJobs } from "../hooks/useSavedJobs";
import type { JobMatch, PortalLink } from "../services/jobService";

function postedLabel(value: string | null) {
  if (!value) return "";
  const days = Math.floor((Date.now() - new Date(value).getTime()) / 86_400_000);
  if (Number.isNaN(days)) return "";
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 31) return `${days} days ago`;
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value));
}

function salaryLabel(min: string | null, max: string | null) {
  const format = (value: string) => Number(value).toLocaleString(undefined, { maximumFractionDigits: 0 });
  if (min && max) return `${format(min)} – ${format(max)}`;
  if (min || max) return format((min ?? max) as string);
  return "";
}

function sourceLabel(match: JobMatch) {
  if (match.job_publisher && match.job_publisher !== match.job_provider) return `via ${match.job_publisher}`;
  return match.job_provider ? `via ${match.job_provider}` : "";
}

function fitLabel(score: number) {
  if (score >= 80) return "Strong fit";
  if (score >= 65) return "Good fit";
  return "Partial fit";
}

export function PortalLinks({ links, query }: { links: PortalLink[]; query?: string }) {
  if (!links.length) return null;
  return (
    <div className="card flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
      <p className="shrink-0 text-sm text-muted">
        Search {query ? <span className="text-ink">“{query}”</span> : "this"} on
      </p>
      <div className="flex flex-wrap gap-2">
        {links.map((link) => (
          <a key={link.name} href={link.url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">
            {link.name} ↗
          </a>
        ))}
      </div>
    </div>
  );
}


export default function JobMatchList({ matches }: { matches: JobMatch[] }) {
  const { isSaved, toggle } = useSavedJobs();
  const [updated, setUpdated] = useState<Record<number, JobMatch>>({}); // re-scored after "I've learned this"
  const [openId, setOpenId] = useState<number | null>(null);
  if (!matches.length) return null;
  return (
    <ul className="card divide-y divide-line">
      {matches.map((original) => {
        const match = updated[original.id] ?? original;
        const score = Math.round(Number(match.overall_score));
        const place = [match.job_location, match.job_remote ? "Remote" : ""].filter(Boolean).join(" · ");
        const meta = [postedLabel(match.job_posted_at), salaryLabel(match.job_salary_min, match.job_salary_max), sourceLabel(match)].filter(Boolean);
        return (
          <li key={match.id} className="flex flex-col gap-4 px-5 py-5 sm:flex-row sm:gap-6">
            <div className="min-w-0 flex-1">
              <h3 className="text-[15px] font-semibold leading-snug">
                {match.job_url ? (
                  <a href={match.job_url} target="_blank" rel="noreferrer" className="hover:underline hover:underline-offset-2">
                    {match.job_title}
                  </a>
                ) : (
                  match.job_title
                )}
              </h3>
              <p className="mt-0.5 text-sm">
                {match.company}
                {place && <span className="text-muted"> · {place}</span>}
              </p>
              {meta.length > 0 && <p className="mt-0.5 text-xs text-faint">{meta.join(" · ")}</p>}
              <p className="mt-2.5 line-clamp-2 text-sm text-muted">{match.job_description}</p>

              {(match.matched_skills.length > 0 || match.missing_skills.length > 0) && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {match.matched_skills.slice(0, 8).map((skill) => (
                    <span key={skill} className="tag tag-good">{skill}</span>
                  ))}
                  {match.missing_skills.slice(0, 4).map((skill) => (
                    <span key={skill} className="tag" title="Asked for in the job, not found in your resume">
                      needs {skill}
                    </span>
                  ))}
                </div>
              )}

              <div className="mt-4 flex flex-wrap gap-2">
                <Link to={`/applications/prepare/${match.job}`} className="btn btn-primary btn-sm">
                  Prepare CV & cover letter
                </Link>
                {match.job_url && (
                  <a href={match.job_url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">
                    View posting ↗
                  </a>
                )}
                <button
                  type="button"
                  onClick={() => toggle(match.job)}
                  aria-pressed={isSaved(match.job)}
                  className={`btn btn-sm ${isSaved(match.job) ? "btn-ghost text-accent" : "btn-ghost"}`}
                >
                  {isSaved(match.job) ? "Saved ✓" : "Save"}
                </button>
                {match.missing_skills.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setOpenId(openId === match.id ? null : match.id)}
                    aria-expanded={openId === match.id}
                    className="btn btn-ghost btn-sm"
                  >
                    {openId === match.id ? "Hide tips" : "Improve your fit"}
                  </button>
                )}
              </div>
              {openId === match.id && (
                <ImproveFit matchId={match.id} onUpdated={(next) => setUpdated((current) => ({ ...current, [next.id]: next }))} />
              )}
            </div>

            <div className="order-first flex shrink-0 items-center gap-3 sm:order-none sm:w-28 sm:flex-col sm:items-end sm:gap-1.5">
              <p className="font-serif text-2xl font-semibold leading-none tabular-nums">{score}%</p>
              <div className="h-1 w-16 rounded-full bg-subtle sm:w-20">
                <div className="h-1 rounded-full bg-accent" style={{ width: `${Math.min(100, Math.max(0, score))}%` }} />
              </div>
              <p className="text-xs text-muted">{fitLabel(score)}</p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
