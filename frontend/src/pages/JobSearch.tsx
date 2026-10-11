import { FormEvent, useEffect, useState } from "react";
import JobFilters, { DEFAULT_FILTERS } from "../components/JobFilters";
import JobMatchList, { PortalLinks, SourceNote } from "../components/JobMatchList";
import PageHeader from "../components/PageHeader";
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
    <div className="page">
      <PageHeader
        title="Find jobs"
        description="Search live openings for any role and place. Results are ranked by how well they fit your resume."
      />

      <form onSubmit={submit} className="card-pad space-y-4">
        <div className="grid gap-4 sm:grid-cols-[1.5fr_1fr]">
          <label className="block">
            <span className="label">Role or keyword</span>
            <input
              required
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="e.g. Financial Analyst, Python Developer"
              className="input"
            />
          </label>
          <label className="block">
            <span className="label">Location</span>
            <input
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              placeholder="e.g. Hyderabad, India"
              className="input"
            />
          </label>
        </div>
        <div className="grid gap-4 sm:grid-cols-[1fr_1fr_auto_auto] sm:items-end">
          <JobFilters value={filters} onChange={setFilters} disabled={searching} />
          <label className="flex h-9 items-center gap-2 text-sm">
            <input type="checkbox" className="checkbox" checked={remoteOnly} onChange={(event) => setRemoteOnly(event.target.checked)} />
            Remote only
          </label>
          <button type="submit" disabled={searching} className="btn btn-primary sm:px-6">
            {searching ? "Searching…" : "Search"}
          </button>
        </div>
      </form>

      <SourceNote sources={sources} />
      {error && <p className="notice notice-error">{error}</p>}
      {searching && (
        <p className="flex items-center gap-3 text-sm text-muted" role="status">
          <span className="spinner" /> Searching job sources and ranking them against your resume…
        </p>
      )}

      {results && !searching && (
        <section className="space-y-4">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-baseline sm:justify-between">
            <h2 className="section-title">
              {results.matches.length
                ? `${results.matches.length} openings for “${results.query}”`
                : `No openings for “${results.query}”`}
              {results.location && <span className="font-normal text-muted"> in {results.location}</span>}
            </h2>
            {results.matches.length > 0 && (
              <p className="text-xs text-faint">From {results.providers.join(", ")} · {results.searched_count} checked</p>
            )}
          </div>
          {results.matches.length === 0 && (
            <p className="empty">Nothing relevant was posted in this time range. Try a longer “Date posted” range or a broader title.</p>
          )}
          {results.warnings.map((warning) => (
            <p key={warning} className="notice notice-warn">{warning}</p>
          ))}
          <JobMatchList matches={results.matches} />
          <PortalLinks links={results.portal_links} query={results.query} />
        </section>
      )}
    </div>
  );
}
