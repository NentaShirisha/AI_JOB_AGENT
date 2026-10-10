import { FormEvent, useEffect, useState } from "react";
import JobFilters, { DEFAULT_FILTERS } from "../components/JobFilters";
import JobMatchList, { PortalLinks, SourceNote } from "../components/JobMatchList";
import { ApiError } from "../services/api";
import { getJobSearchDefaults, searchJobs, type JobSearchResults, type JobSource } from "../services/jobService";

export default function JobSearch() {
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("");
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [sources, setSources] = useState<JobSource[]>([]);
  const [results, setResults] = useState<JobSearchResults | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJobSearchDefaults()
      .then((defaults) => {
        setSources(defaults.sources);
        setQuery((current) => current || defaults.default_query);
        setLocation((current) => current || defaults.default_location);
      })
      .catch(() => undefined);
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setError(null);
    try {
      const found = await searchJobs({ query, location, remote_only: remoteOnly, ...filters });
      setResults(found);
      setSources(found.sources);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Job search failed.");
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <header>
        <h2 className="text-2xl font-semibold">Find jobs</h2>
        <p className="mt-1 text-sm text-slate-500">
          Search live openings for any role and location. Results are ranked by how well they fit your resume.
        </p>
      </header>

      <form
        onSubmit={submit}
        className="grid gap-3 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-[1.4fr_1fr_auto] sm:items-end"
      >
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Job title, skill or keyword</span>
          <input
            required
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="e.g. Strategic Finance Analyst"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          />
        </label>
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Location</span>
          <input
            value={location}
            onChange={(event) => setLocation(event.target.value)}
            placeholder="e.g. Hyderabad, India"
            className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
          />
        </label>
        <button
          type="submit"
          disabled={searching}
          className="rounded-lg bg-brand-600 px-5 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
        >
          {searching ? "Searching..." : "Search jobs"}
        </button>
        <div className="grid gap-3 sm:col-span-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <JobFilters value={filters} onChange={setFilters} disabled={searching} />
          <label className="flex items-center gap-2 pb-2 text-sm">
            <input type="checkbox" checked={remoteOnly} onChange={(event) => setRemoteOnly(event.target.checked)} /> Remote only
          </label>
        </div>
      </form>

      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {searching && (
        <p className="flex items-center gap-3 text-sm text-brand-700 dark:text-brand-100" role="status">
          <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
          Searching job sources and ranking against your profile...
        </p>
      )}

      <SourceNote sources={sources} />

      {results && (
        <section className="space-y-4">
          <p className="text-sm text-slate-500">
            {results.matches.length
              ? `Top ${results.matches.length} of ${results.searched_count} live openings from ${results.providers.join(", ")}.`
              : `No “${results.query}” openings${results.location ? ` in ${results.location}` : ""} were posted in this time range. Try a longer “Date posted” range or a broader title.`}
          </p>
          {results.warnings.map((warning) => (
            <p key={warning} className="text-xs text-amber-700">{warning}</p>
          ))}
          <PortalLinks links={results.portal_links} query={results.query} />
          <JobMatchList matches={results.matches} />
        </section>
      )}
    </div>
  );
}
