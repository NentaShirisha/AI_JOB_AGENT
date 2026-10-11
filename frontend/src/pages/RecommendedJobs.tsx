import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import JobMatchList from "../components/JobMatchList";
import PageHeader from "../components/PageHeader";
import { ApiError } from "../services/api";
import { listRecommendations, type JobMatch, type PostedWithin } from "../services/jobService";

export default function RecommendedJobs() {
  const [recommendations, setRecommendations] = useState<JobMatch[]>([]);
  const [search, setSearch] = useState("");
  const [minScore, setMinScore] = useState(70);
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [postedWithin, setPostedWithin] = useState<PostedWithin>("30");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    setLoading(true);
    try {
      setRecommendations(await listRecommendations({ minScore, search, remoteOnly, postedWithin }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load recommendations.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, [minScore, remoteOnly, postedWithin]);

  function submit(event: FormEvent) {
    event.preventDefault();
    refresh();
  }

  return (
    <div className="page">
      <PageHeader
        title="Recommended"
        description="Every job you've searched so far, filtered to the ones that fit your resume best."
      />

      <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Filter by title, company or description" className="input sm:max-w-sm" />
        <select aria-label="Minimum fit" value={minScore} onChange={(event) => setMinScore(Number(event.target.value))} className="input sm:w-40">
          <option value="50">50% fit or more</option>
          <option value="70">70% fit or more</option>
          <option value="80">80% fit or more</option>
          <option value="90">90% fit or more</option>
        </select>
        <select aria-label="Date posted" value={postedWithin} onChange={(event) => setPostedWithin(event.target.value as PostedWithin)} className="input sm:w-40">
          <option value="1">Past 24 hours</option>
          <option value="3">Past 3 days</option>
          <option value="7">Past week</option>
          <option value="30">Past month</option>
          <option value="any">Any time</option>
        </select>
        <label className="flex items-center gap-2 px-1 text-sm">
          <input type="checkbox" className="checkbox" checked={remoteOnly} onChange={(event) => setRemoteOnly(event.target.checked)} />
          Remote only
        </label>
        <button type="submit" className="btn btn-secondary sm:ml-auto">Filter</button>
      </form>

      {error && <p className="notice notice-error">{error}</p>}
      {loading && <p className="text-sm text-muted">Loading…</p>}
      {!loading && recommendations.length === 0 && (
        <p className="empty">
          Nothing at this level yet. Run a search in <Link to="/find-jobs" className="link">Find jobs</Link> or widen the filters.
        </p>
      )}
      {!loading && <JobMatchList matches={recommendations} />}
    </div>
  );
}
