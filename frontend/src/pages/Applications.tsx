import { FormEvent, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import { ApiError } from "../services/api";
import { listApplications, updateApplication, type Application } from "../services/applicationService";

export const STATUSES = ["saved", "preparing", "ready_for_review", "approved", "applied", "under_review", "interview", "rejected", "selected"];

export const STATUS_LABELS: Record<string, string> = {
  saved: "Saved",
  preparing: "Preparing",
  ready_for_review: "Ready for review",
  approved: "Approved",
  applied: "Applied",
  under_review: "Under review",
  interview: "Interview",
  rejected: "Rejected",
  selected: "Selected",
};

function shortDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { day: "numeric", month: "short" }).format(new Date(value));
}

export default function Applications() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      setApplications(await listApplications({ search, status }));
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load applications.");
    } finally {
      setLoading(false);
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

  function submit(event: FormEvent) {
    event.preventDefault();
    refresh();
  }

  return (
    <div className="page">
      <PageHeader title="Applications" description="Every job you've prepared for. Update the status as things move." />

      <form onSubmit={submit} className="flex flex-col gap-2 sm:flex-row">
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by role, company or notes" className="input sm:max-w-sm" />
        <select value={status} onChange={(event) => setStatus(event.target.value)} className="input sm:w-48">
          <option value="">All statuses</option>
          {STATUSES.map((value) => <option key={value} value={value}>{STATUS_LABELS[value]}</option>)}
        </select>
        <button className="btn btn-secondary">Search</button>
      </form>

      {error && <p className="notice notice-error">{error}</p>}
      {loading && <p className="text-sm text-muted">Loading…</p>}
      {!loading && applications.length === 0 && (
        <p className="empty">No applications here yet. Prepare one from <Link to="/find-jobs" className="link">Find jobs</Link>.</p>
      )}

      {applications.length > 0 && (
        <div className="card overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-line bg-subtle/60 text-left text-xs text-muted">
              <tr>
                <th className="px-5 py-2.5 font-medium">Role</th>
                <th className="hidden px-3 py-2.5 font-medium sm:table-cell">Updated</th>
                <th className="px-3 py-2.5 font-medium">Status</th>
                <th className="px-5 py-2.5" />
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {applications.map((application) => (
                <tr key={application.id} className="hover:bg-subtle/50">
                  <td className="px-5 py-3">
                    <p className="font-medium">{application.job_title}</p>
                    <p className="text-xs text-muted">{application.company}</p>
                  </td>
                  <td className="hidden px-3 py-3 text-muted sm:table-cell">
                    {application.applied_at ? `Applied ${shortDate(application.applied_at)}` : shortDate(application.updated_at)}
                  </td>
                  <td className="px-3 py-3">
                    <select
                      aria-label={`Status for ${application.job_title}`}
                      value={application.status}
                      disabled={savingId === application.id}
                      onChange={(event) => changeStatus(application, event.target.value)}
                      className="input w-40 py-1.5 text-[13px]"
                    >
                      {STATUSES.map((value) => <option key={value} value={value}>{STATUS_LABELS[value]}</option>)}
                    </select>
                  </td>
                  <td className="px-5 py-3 text-right">
                    <Link to={`/applications/${application.id}`} className="link text-sm">Open</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
