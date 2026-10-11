import { useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import { ApiError } from "../services/api";
import { getAnalytics, type Analytics as AnalyticsData } from "../services/analyticsService";
import { STATUSES, STATUS_LABELS } from "./Applications";

export default function Analytics() {
  const [analytics, setAnalytics] = useState<AnalyticsData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAnalytics().then(setAnalytics).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load analytics."));
  }, []);

  const header = <PageHeader title="Analytics" description="How your search is going, from jobs found to offers." />;
  if (error) return <div className="page">{header}<p className="notice notice-error">{error}</p></div>;
  if (!analytics) return <div className="page">{header}<p className="text-sm text-muted">Loading…</p></div>;

  const stages = STATUSES.map((status) => [status, analytics.status_breakdown[status] ?? 0] as const);
  const largest = Math.max(1, ...stages.map(([, count]) => count));
  const total = stages.reduce((sum, [, count]) => sum + count, 0);

  return (
    <div className="page">
      {header}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Jobs found" value={analytics.jobs_discovered} />
        <StatCard label="Strong matches" value={analytics.high_matches} hint="70% fit or higher" />
        <StatCard label="Applications" value={analytics.applications_prepared} />
        <StatCard label="Interviews" value={analytics.interviews} />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
        <section className="card-pad">
          <h2 className="section-title">Conversion</h2>
          <dl className="mt-5 grid grid-cols-2 gap-x-6 gap-y-6">
            {([
              ["Response rate", `${analytics.response_rate}%`],
              ["Interview rate", `${analytics.interview_rate}%`],
              ["Submitted", analytics.applications_submitted],
              ["Offers", analytics.offers],
            ] as const).map(([label, value]) => (
              <div key={label}>
                <dt className="text-[13px] text-muted">{label}</dt>
                <dd className="mt-1 font-serif text-2xl font-semibold tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section className="card-pad">
          <h2 className="section-title">Pipeline</h2>
          {total === 0 ? (
            <p className="mt-4 text-sm text-muted">No applications tracked yet.</p>
          ) : (
            <ul className="mt-5 space-y-2.5">
              {stages.map(([status, count]) => (
                <li key={status} className="grid grid-cols-[8.5rem_1fr_2rem] items-center gap-3 text-sm">
                  <span className="text-muted">{STATUS_LABELS[status]}</span>
                  <span className="h-2 rounded-sm bg-subtle">
                    <span className="block h-2 rounded-sm bg-accent/70" style={{ width: `${(count / largest) * 100}%` }} />
                  </span>
                  <span className="text-right tabular-nums">{count}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
