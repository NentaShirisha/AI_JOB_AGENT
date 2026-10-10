import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../services/api";
import { listApplications, updateApplication, type Application } from "../services/applicationService";

const statuses = ["saved", "preparing", "ready_for_review", "approved", "applied", "under_review", "interview", "rejected", "selected"];

export default function Applications() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [savingId, setSavingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      setApplications(await listApplications({ search, status }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load applications.");
    }
  }

  useEffect(() => { refresh(); }, [status]);

  async function changeStatus(application: Application, nextStatus: string) {
    setSavingId(application.id);
    try {
      const updated = await updateApplication(application.id, { status: nextStatus });
      setApplications((current) => current.map((item) => item.id === updated.id ? updated : item));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update status.");
    } finally {
      setSavingId(null);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <header><h2 className="text-2xl font-semibold">Applications</h2><p className="mt-1 text-sm text-slate-500">Review and approve preparation drafts before any manual submission.</p></header>
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <form onSubmit={(event) => { event.preventDefault(); refresh(); }} className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-5 sm:flex-row dark:border-slate-800 dark:bg-slate-900"><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search role, company, or notes" className="min-w-0 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950" /><select value={status} onChange={(event) => setStatus(event.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm capitalize dark:border-slate-700 dark:bg-slate-950"><option value="">All statuses</option>{statuses.map((value) => <option key={value} value={value}>{value.replace(/_/g, " ")}</option>)}</select><button className="rounded-lg border border-slate-300 px-4 py-2 text-sm dark:border-slate-700">Filter</button></form>
      {applications.length === 0 && <p className="rounded-xl border border-dashed border-slate-300 p-10 text-center text-sm text-slate-500 dark:border-slate-700">No applications match these filters.</p>}
      <section className="space-y-3">{applications.map((application) => <article key={application.id} className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 sm:flex-row sm:items-center sm:justify-between"><div><h3 className="font-semibold">{application.job_title}</h3><p className="text-sm text-slate-500">{application.company}</p><p className="mt-1 text-xs text-slate-400">{application.applied_at ? `Applied ${new Date(application.applied_at).toLocaleDateString()}` : `Updated ${new Date(application.updated_at).toLocaleDateString()}`}</p></div><div className="flex flex-wrap items-center gap-3"><select value={application.status} disabled={savingId === application.id} onChange={(event) => changeStatus(application, event.target.value)} className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs capitalize dark:border-slate-700 dark:bg-slate-950">{statuses.map((value) => <option key={value} value={value}>{value.replace(/_/g, " ")}</option>)}</select><Link to={`/applications/${application.id}`} className="text-sm font-medium text-brand-700">Review</Link></div></article>)}</section>
    </div>
  );
}
