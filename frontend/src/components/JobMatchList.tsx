import { Link } from "react-router-dom";
import type { JobMatch, JobSource, PortalLink } from "../services/jobService";

function postedLabel(value: string | null) {
  if (!value) return "";
  const days = Math.floor((Date.now() - new Date(value).getTime()) / 86_400_000);
  if (Number.isNaN(days)) return "";
  if (days <= 0) return "Posted today";
  if (days === 1) return "Posted yesterday";
  if (days < 31) return `Posted ${days} days ago`;
  return `Posted ${new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value))}`;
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

export function PortalLinks({ links, query }: { links: PortalLink[]; query?: string }) {
  if (!links.length) return null;
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <p className="text-sm font-medium">Also search {query ? `“${query}” ` : ""}on</p>
      <div className="mt-2 flex flex-wrap gap-2">
        {links.map((link) => (
          <a
            key={link.name}
            href={link.url}
            target="_blank"
            rel="noreferrer"
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
          >
            {link.name} ↗
          </a>
        ))}
      </div>
    </div>
  );
}

export function SourceNote({ sources }: { sources: JobSource[] }) {
  const disabled = sources.filter((source) => !source.enabled);
  if (!disabled.length) return null;
  return (
    <details className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900 dark:border-amber-900 dark:bg-amber-950/30 dark:text-amber-100">
      <summary className="cursor-pointer font-medium">
        Searching {sources.length - disabled.length} of {sources.length} sources. Add free API keys to include LinkedIn, Indeed, Naukri and on-site jobs.
      </summary>
      <ul className="mt-2 list-disc space-y-1 pl-5">
        {disabled.map((source) => (
          <li key={source.name}>
            <strong>{source.name}</strong> ({source.covers}): set <code>{source.setting_names.join(" + ")}</code> in <code>.env</code> and restart the backend.
          </li>
        ))}
      </ul>
    </details>
  );
}

export default function JobMatchList({ matches }: { matches: JobMatch[] }) {
  return (
    <div className="space-y-4">
      {matches.map((match) => {
        const meta = [match.company, match.job_location, match.job_remote ? "Remote" : ""].filter(Boolean).join(" · ");
        const details = [postedLabel(match.job_posted_at), salaryLabel(match.job_salary_min, match.job_salary_max), sourceLabel(match)].filter(Boolean);
        return (
          <article key={match.id} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div className="min-w-0">
                <h4 className="font-semibold">{match.job_title}</h4>
                <p className="text-sm text-slate-500">{meta}</p>
                {details.length > 0 && <p className="mt-0.5 text-xs text-slate-400">{details.join(" · ")}</p>}
              </div>
              <div className="shrink-0 text-left sm:text-right">
                <p className="text-2xl font-semibold text-brand-700 dark:text-brand-100">{Math.round(Number(match.overall_score))}%</p>
                <p className="text-xs text-slate-500">profile match</p>
              </div>
            </div>
            <p className="mt-3 line-clamp-3 text-sm text-slate-600 dark:text-slate-300">{match.job_description.slice(0, 400)}</p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {match.matched_skills.slice(0, 10).map((skill) => (
                <span key={skill} className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs text-emerald-700">{skill}</span>
              ))}
              {match.missing_skills.slice(0, 5).map((skill) => (
                <span key={skill} className="rounded-full bg-amber-50 px-2 py-0.5 text-xs text-amber-700">Missing: {skill}</span>
              ))}
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-3">
              {match.job_url && (
                <a href={match.job_url} target="_blank" rel="noreferrer" className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700">
                  Apply ↗
                </a>
              )}
              <Link to={`/applications/prepare/${match.job}`} className="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50 dark:text-brand-100">
                Prepare cover letter & answers
              </Link>
            </div>
          </article>
        );
      })}
    </div>
  );
}
