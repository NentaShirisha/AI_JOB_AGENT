import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import { resetSavedJobs } from "../hooks/useSavedJobs";
import { ApiError } from "../services/api";
import {
  createJob,
  listSavedJobs,
  listSimilarJobs,
  matchJob,
  unsaveJob,
  type Job,
  type JobMatch,
} from "../services/jobService";

const emptyForm = {
  title: "",
  company: "",
  description: "",
  location: "",
  url: "",
  experience_required: "",
  skills: "",
  remote: false,
};

const formFields = [
  ["title", "Job title", true],
  ["company", "Company", true],
  ["location", "Location", false],
  ["url", "Link to the posting", false],
  ["experience_required", "Experience required", false],
  ["skills", "Skills (comma separated)", false],
] as const;

export default function Jobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [matches, setMatches] = useState<Record<number, JobMatch>>({});
  const [similar, setSimilar] = useState<Record<number, Job[]>>({});
  const [form, setForm] = useState(emptyForm);
  const [showForm, setShowForm] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh(term = search) {
    try {
      setJobs(await listSavedJobs(term));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load jobs.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh("");
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const job = await createJob({
        ...form,
        skills: form.skills.split(",").map((item) => item.trim()).filter(Boolean),
      });
      setJobs((current) => [job, ...current]);
      setForm(emptyForm);
      setShowForm(false);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save job.");
    } finally {
      setSaving(false);
    }
  }

  async function remove(job: Job) {
    setJobs((current) => current.filter((item) => item.id !== job.id));
    try {
      await unsaveJob(job.id);
      resetSavedJobs(); // other pages re-read which jobs are saved
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not remove the job.");
      refresh();
    }
  }

  async function calculateMatch(job: Job) {
    try {
      const result = await matchJob(job.id);
      setMatches((current) => ({ ...current, [job.id]: result }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not calculate match.");
    }
  }

  async function showSimilar(job: Job) {
    try {
      const result = await listSimilarJobs(job.id);
      setSimilar((current) => ({ ...current, [job.id]: result }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load similar jobs.");
    }
  }

  return (
    <div className="page">
      <PageHeader
        title="Saved jobs"
        description="Jobs you saved with the Save button, plus any you add yourself, such as a posting you found on LinkedIn or a company site."
        actions={
          <button type="button" onClick={() => setShowForm((value) => !value)} className="btn btn-secondary">
            {showForm ? "Close" : "Add a job"}
          </button>
        }
      />

      {error && <p className="notice notice-error">{error}</p>}

      {showForm && (
        <form onSubmit={submit} className="card-pad space-y-4">
          <div>
            <h2 className="section-title">Add a job</h2>
            <p className="mt-1 text-sm text-muted">Paste the details from the posting. Nothing is submitted anywhere.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {formFields.map(([key, label, required]) => (
              <label key={key} className="block">
                <span className="label">{label}</span>
                <input required={required} value={form[key]} onChange={(event) => setForm({ ...form, [key]: event.target.value })} className="input" />
              </label>
            ))}
          </div>
          <label className="block">
            <span className="label">Description</span>
            <textarea required rows={6} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} className="input" />
          </label>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="checkbox" checked={form.remote} onChange={(event) => setForm({ ...form, remote: event.target.checked })} />
              Remote role
            </label>
            <button type="submit" disabled={saving} className="btn btn-primary">{saving ? "Saving…" : "Save job"}</button>
          </div>
        </form>
      )}

      <form onSubmit={(event) => { event.preventDefault(); refresh(); }} className="flex gap-2">
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by title, company or description" className="input sm:max-w-sm" />
        <button className="btn btn-secondary">Search</button>
      </form>

      {loading && <p className="text-sm text-muted">Loading…</p>}
      {!loading && jobs.length === 0 && (
        <p className="empty">
          {search
            ? "No saved jobs match that search."
            : <>You haven't saved any jobs yet. Click <strong>Save</strong> on a job in <Link to="/find-jobs" className="link">Find jobs</Link>, Resume or Recommended, or add one yourself.</>}
        </p>
      )}

      {jobs.length > 0 && (
        <ul className="card divide-y divide-line">
          {jobs.map((job) => (
            <li key={job.id} className="px-5 py-5">
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0">
                  <h3 className="text-[15px] font-semibold leading-snug">{job.title}</h3>
                  <p className="mt-0.5 text-sm">
                    {job.company}
                    {(job.location || job.remote) && (
                      <span className="text-muted"> · {[job.location, job.remote ? "Remote" : ""].filter(Boolean).join(" · ")}</span>
                    )}
                  </p>
                </div>
                {matches[job.id] && (
                  <p className="shrink-0 font-serif text-xl font-semibold tabular-nums">{Math.round(Number(matches[job.id].overall_score))}%</p>
                )}
              </div>
              <p className="mt-2 line-clamp-2 text-sm text-muted">{job.description}</p>
              {job.skills.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {job.skills.slice(0, 10).map((skill) => <span key={skill} className="tag">{skill}</span>)}
                </div>
              )}
              {matches[job.id] && <p className="mt-3 text-sm text-muted">{matches[job.id].explanation}</p>}
              <div className="mt-4 flex flex-wrap gap-2">
                <Link to={`/applications/prepare/${job.id}`} className="btn btn-primary btn-sm">Prepare CV & cover letter</Link>
                {job.url && <a href={job.url} target="_blank" rel="noreferrer" className="btn btn-secondary btn-sm">View posting ↗</a>}
                <button type="button" onClick={() => calculateMatch(job)} className="btn btn-ghost btn-sm">Check fit</button>
                <button type="button" onClick={() => showSimilar(job)} className="btn btn-ghost btn-sm">Similar jobs</button>
                <button type="button" onClick={() => remove(job)} className="btn btn-ghost btn-sm sm:ml-auto">Remove</button>
              </div>
              {similar[job.id] && (
                <div className="mt-4 border-t border-line pt-3">
                  <p className="text-[13px] font-medium">Similar saved jobs</p>
                  {similar[job.id].length === 0 ? (
                    <p className="mt-1 text-sm text-muted">None yet.</p>
                  ) : (
                    <ul className="mt-1.5 space-y-1">
                      {similar[job.id].map((item) => (
                        <li key={item.id} className="flex items-center justify-between gap-3 text-sm">
                          <span className="truncate">{item.title} <span className="text-muted">· {item.company}</span></span>
                          <Link to={`/applications/prepare/${item.id}`} className="link shrink-0">Prepare</Link>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
