import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../services/api";
import { listRecommendations, type JobMatch } from "../services/jobService";

export default function RecommendedJobs() {
  const [recommendations, setRecommendations] = useState<JobMatch[]>([]);
  const [search, setSearch] = useState("");
  const [minScore, setMinScore] = useState(70);
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    setLoading(true);
    try {
      setRecommendations(await listRecommendations({ minScore, search, remoteOnly }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load recommendations.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, [minScore, remoteOnly]);

  function submit(event: FormEvent) {
    event.preventDefault();
    refresh();
  }

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header>
        <h2 className="text-2xl font-semibold">Recommended jobs</h2>
        <p className="mt-1 text-sm text-slate-500">Your strongest persisted matches, ranked by the hybrid scoring engine.</p>
      </header>
      <form onSubmit={submit} className="grid gap-3 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-[1fr_auto_auto] sm:items-end">
        <label className="block text-sm"><span className="mb-1 block font-medium">Search</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Title, company, or description" className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" /></label>
        <label className="block text-sm"><span className="mb-1 block font-medium">Minimum match</span><select value={minScore} onChange={(event) => setMinScore(Number(event.target.value))} className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"><option value="50">50%+</option><option value="70">70%+</option><option value="80">80%+</option><option value="90">90%+</option></select></label>
        <label className="flex items-center gap-2 pb-2 text-sm"><input type="checkbox" checked={remoteOnly} onChange={(event) => setRemoteOnly(event.target.checked)} /> Remote only</label>
        <button type="submit" className="rounded-lg border border-slate-300 px-4 py-2 text-sm dark:border-slate-700 sm:col-start-1 sm:w-fit">Apply search</button>
      </form>
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {loading && <p className="text-sm text-slate-500">Loading recommendations...</p>}
      {!loading && recommendations.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 p-10 text-center text-sm text-slate-500 dark:border-slate-700">No recommendations meet these filters. Calculate matches from the Jobs page first.</p>}
      <section className="space-y-4">
        {recommendations.map((match) => <article key={match.id} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between"><div><h3 className="text-lg font-semibold">{match.job_title}</h3><p className="text-sm text-slate-500">{match.company}{match.job_location ? ` · ${match.job_location}` : ""}{match.job_remote ? " · Remote" : ""}</p></div><div className="text-left sm:text-right"><p className="text-2xl font-semibold text-brand-700">{match.overall_score}%</p><p className="text-xs text-slate-500">overall match</p></div></div><p className="mt-4 text-sm text-slate-600 dark:text-slate-300">{match.explanation}</p><div className="mt-4 grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">{([['Skills', match.skill_score], ['Experience', match.experience_score], ['Location', match.location_score], ['Salary', match.salary_score], ['Semantic', match.semantic_score]] as const).map(([label, score]) => <div key={label} className="rounded-lg bg-slate-50 p-2 dark:bg-slate-800"><strong>{label}</strong><br />{score}%</div>)}</div><div className="mt-4 flex flex-wrap items-center gap-2">{match.matched_skills.map((skill) => <span key={`matched-${skill}`} className="rounded-full bg-emerald-50 px-2 py-1 text-xs text-emerald-700">{skill}</span>)}{match.missing_skills.map((skill) => <span key={`missing-${skill}`} className="rounded-full bg-amber-50 px-2 py-1 text-xs text-amber-700">Missing: {skill}</span>)}<Link to={`/applications/prepare/${match.job}`} className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white">Prepare application</Link>{match.job_url && <a href={match.job_url} target="_blank" rel="noreferrer" className="text-sm font-medium text-brand-700">Open listing</a>}</div></article>)}
      </section>
    </div>
  );
}
