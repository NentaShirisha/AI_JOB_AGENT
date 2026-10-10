import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../services/api";
import {
  createJob,
  listJobs,
  listSimilarJobs,
  matchJob,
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

export default function Jobs() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [matches, setMatches] = useState<Record<number, JobMatch>>({});
  const [similar, setSimilar] = useState<Record<number, Job[]>>({});
  const [form, setForm] = useState(emptyForm);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function refresh(term = search) {
    try {
      setJobs(await listJobs(term));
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
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save job.");
    } finally {
      setSaving(false);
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
    <div className="mx-auto max-w-6xl space-y-8">
      <header>
        <h2 className="text-2xl font-semibold">Jobs</h2>
        <p className="mt-1 text-sm text-slate-500">
          Jobs you found or saved. Paste any listing (LinkedIn, Naukri, company site) to analyse it and prepare an application.
        </p>
      </header>
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      <Link to="/find-jobs" className="block rounded-xl border border-brand-100 bg-brand-50 p-5 text-sm text-brand-700 hover:bg-brand-100 dark:border-slate-800 dark:bg-slate-900 dark:text-brand-100">
        <strong>Looking for new openings?</strong> Use Find jobs to search live listings for any role and location, ranked against your resume.
      </Link>

      <section className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
        <form onSubmit={submit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
          <h3 className="font-semibold">Add a job or LinkedIn listing</h3>
          {([
            ["title", "Job title"],
            ["company", "Company"],
            ["location", "Location"],
            ["url", "Public or LinkedIn job URL"],
            ["experience_required", "Experience required"],
            ["skills", "Skills"],
          ] as const).map(([key, label]) => (
            <label key={key} className="block text-sm">
              <span className="mb-1 block font-medium">{label}</span>
              <input required={key === "title" || key === "company"} value={form[key]} onChange={(event) => setForm({ ...form, [key]: event.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" />
            </label>
          ))}
          <label className="block text-sm"><span className="mb-1 block font-medium">Description</span><textarea required rows={6} value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" /></label>
          <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.remote} onChange={(event) => setForm({ ...form, remote: event.target.checked })} /> Remote role</label>
          <p className="text-xs text-slate-500">LinkedIn login and automatic submission are not used. Paste the public URL and description instead.</p>
          <button type="submit" disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">{saving ? "Saving..." : "Save job"}</button>
        </form>

        <section className="space-y-4">
          <form onSubmit={(event) => { event.preventDefault(); refresh(); }} className="flex gap-2"><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search title, company, or description" className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" /><button className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700">Search</button></form>
          {loading && <p className="text-sm text-slate-500">Loading jobs...</p>}
          {!loading && jobs.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500 dark:border-slate-700">No jobs saved yet.</p>}
          {jobs.map((job) => (
            <article key={job.id} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-start justify-between gap-3"><div><h3 className="font-semibold">{job.title}</h3><p className="text-sm text-slate-500">{job.company}{job.location ? ` · ${job.location}` : ""}</p></div>{job.remote && <span className="rounded-full bg-emerald-50 px-2 py-1 text-xs text-emerald-700">Remote</span>}</div>
              <p className="mt-3 line-clamp-3 whitespace-pre-line text-sm text-slate-600 dark:text-slate-300">{job.description}</p>
              <div className="mt-4 flex flex-wrap gap-2">{job.skills.map((skill) => <span key={skill} className="rounded-full bg-slate-100 px-2 py-1 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">{skill}</span>)}</div>
              <div className="mt-4 flex flex-wrap items-center gap-3">{job.url && <a href={job.url} target="_blank" rel="noreferrer" className="text-sm font-medium text-brand-700">Open listing</a>}<Link to={`/applications/prepare/${job.id}`} className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white">Prepare application</Link><button type="button" onClick={() => calculateMatch(job)} className="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700">Calculate match</button><button type="button" onClick={() => showSimilar(job)} className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 dark:border-slate-700 dark:text-slate-200">Similar jobs</button></div>
              {matches[job.id] && <div className="mt-4 rounded-lg bg-brand-50 p-4 text-sm text-slate-700"><p className="text-lg font-semibold text-brand-700">{matches[job.id].overall_score}% match</p><p className="mt-1">{matches[job.id].explanation}</p></div>}
              {similar[job.id] && <div className="mt-4 border-t border-slate-100 pt-4 dark:border-slate-800"><h4 className="text-sm font-semibold">Similar saved jobs</h4>{similar[job.id].length === 0 ? <p className="mt-2 text-sm text-slate-500">No similar jobs saved yet.</p> : <div className="mt-2 space-y-2">{similar[job.id].map((item) => <div key={item.id} className="flex items-center justify-between gap-3 text-sm"><span>{item.title} · {item.company}</span><Link to={`/applications/prepare/${item.id}`} className="text-brand-700">Prepare</Link></div>)}</div>}</div>}
            </article>
          ))}
        </section>
      </section>
    </div>
  );
}
