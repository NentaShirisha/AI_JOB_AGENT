import { useEffect, useState } from "react";
import StatCard from "../components/StatCard";
import { ApiError } from "../services/api";
import { getAnalytics, type Analytics as AnalyticsData } from "../services/analyticsService";

const labels: Record<string, string> = {
  saved: "Saved", preparing: "Preparing", ready_for_review: "Ready for review", approved: "Approved",
  applied: "Applied", under_review: "Under review", interview: "Interview", rejected: "Rejected", selected: "Selected",
};

export default function Analytics() {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAnalytics().then(setAnalytics).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load analytics."));
  }, []);

  if (error) return <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>;
  if (!analytics) return <p className="text-slate-500">Loading analytics...</p>;

  return <div className="mx-auto max-w-6xl space-y-8"><header><h2 className="text-2xl font-semibold">Analytics</h2><p className="mt-1 text-sm text-slate-500">Candidate-scoped activity across jobs, matches, and applications.</p></header><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><StatCard label="Jobs discovered" value={analytics.jobs_discovered} /><StatCard label="High matches" value={analytics.high_matches} /><StatCard label="Applications" value={analytics.applications_prepared} /><StatCard label="Interviews" value={analytics.interviews} /></div><section className="grid gap-6 lg:grid-cols-2"><div className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"><h3 className="font-semibold">Conversion</h3><div className="mt-4 grid grid-cols-2 gap-4"><div><p className="text-3xl font-semibold">{analytics.response_rate}%</p><p className="text-sm text-slate-500">Response rate</p></div><div><p className="text-3xl font-semibold">{analytics.interview_rate}%</p><p className="text-sm text-slate-500">Interview rate</p></div><div><p className="text-3xl font-semibold">{analytics.applications_submitted}</p><p className="text-sm text-slate-500">Submitted</p></div><div><p className="text-3xl font-semibold">{analytics.offers}</p><p className="text-sm text-slate-500">Selected</p></div></div></div><div className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"><h3 className="font-semibold">Application pipeline</h3><div className="mt-4 space-y-3">{Object.entries(analytics.status_breakdown).filter(([, count]) => count > 0).map(([status, count]) => <div key={status} className="flex items-center justify-between border-b border-slate-100 pb-2 text-sm dark:border-slate-800"><span>{labels[status] || status}</span><strong>{count}</strong></div>)}{Object.values(analytics.status_breakdown).every((count) => count === 0) && <p className="text-sm text-slate-500">No applications tracked yet.</p>}</div></div></section></div>;
}
