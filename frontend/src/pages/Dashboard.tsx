import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PageHeader from "../components/PageHeader";
import StatCard from "../components/StatCard";
import { useAuth } from "../hooks/useAuth";
import { getAnalytics, type Analytics } from "../services/analyticsService";
import { listApplications, type Application } from "../services/applicationService";
import { listResumes, type Resume } from "../services/resumeService";
import { STATUS_LABELS } from "./Applications";

function greeting() {
  const hour = new Date().getHours();
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

export default function Dashboard() {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [applications, setApplications] = useState<Application[]>([]);
  const [resume, setResume] = useState<Resume | null | undefined>(undefined);

  useEffect(() => {
    getAnalytics().then(setAnalytics).catch(() => undefined);
    listApplications().then((items) => setApplications(items.slice(0, 5))).catch(() => undefined);
    listResumes().then((items) => setResume(items[0] ?? null)).catch(() => setResume(null));
  }, []);

  const value = (number: number | undefined) => (analytics ? number ?? 0 : "–");
  const hasResume = resume?.parse_status === "parsed";

  return (
    <div className="page">
      <PageHeader
        title={`${greeting()}, ${user?.first_name || user?.username}`}
        description="Here is where your search stands."
        actions={<Link to="/find-jobs" className="btn btn-primary">Find jobs</Link>}
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Jobs found" value={value(analytics?.jobs_discovered)} />
        <StatCard label="Strong matches" value={value(analytics?.high_matches)} hint="70% fit or higher" />
        <StatCard label="Applications" value={value(analytics?.applications_prepared)} />
        <StatCard label="Interviews" value={value(analytics?.interviews)} />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
        <section className="card">
          <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
            <h2 className="section-title">Recent applications</h2>
            <Link to="/applications" className="text-sm text-muted hover:text-ink">View all</Link>
          </div>
          {applications.length === 0 ? (
            <p className="px-5 py-8 text-sm text-muted">
              Nothing yet. Open a job from <Link to="/find-jobs" className="link">Find jobs</Link> and prepare a CV and cover letter for it.
            </p>
          ) : (
            <ul className="divide-y divide-line">
              {applications.map((application) => (
                <li key={application.id}>
                  <Link to={`/applications/${application.id}`} className="flex items-center justify-between gap-4 px-5 py-3 hover:bg-subtle">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">{application.job_title}</p>
                      <p className="truncate text-xs text-muted">{application.company}</p>
                    </div>
                    <span className="tag shrink-0">{STATUS_LABELS[application.status] ?? application.status}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="card-pad space-y-5">
          <h2 className="section-title">Next steps</h2>
          <ol className="space-y-4 text-sm">
            <li className="flex gap-3">
              <span className={`mt-0.5 h-2 w-2 shrink-0 rounded-full ${hasResume ? "bg-accent" : "bg-line-strong"}`} />
              <div>
                <p className="font-medium">{hasResume ? "Resume is ready" : "Add your resume"}</p>
                <p className="text-muted">
                  {resume === undefined
                    ? "Checking…"
                    : hasResume
                      ? <>Using <span className="text-ink">{resume?.original_filename}</span>. <Link to="/resume" className="link">Update it</Link></>
                      : <>We read it once to build your profile. <Link to="/resume" className="link">Upload resume</Link></>}
                </p>
              </div>
            </li>
            <li className="flex gap-3">
              <span className="mt-0.5 h-2 w-2 shrink-0 rounded-full bg-line-strong" />
              <div>
                <p className="font-medium">Set what you're looking for</p>
                <p className="text-muted">Roles, locations and salary sharpen every match. <Link to="/preferences" className="link">Preferences</Link></p>
              </div>
            </li>
            <li className="flex gap-3">
              <span className="mt-0.5 h-2 w-2 shrink-0 rounded-full bg-line-strong" />
              <div>
                <p className="font-medium">Review your best matches</p>
                <p className="text-muted">Jobs ranked against your resume. <Link to="/recommendations" className="link">Recommended</Link></p>
              </div>
            </li>
          </ol>
        </section>
      </div>
    </div>
  );
}
