import { Link } from "react-router-dom";
import StatCard from "../components/StatCard";
import { useAuth } from "../hooks/useAuth";

export default function Dashboard() {
  const { user } = useAuth();

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight">Dashboard</h2>
        <p className="mt-1 text-slate-500">
          Hello {user?.first_name || user?.username}. Upload a resume to build your structured profile with local AI.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Jobs Found" value="—" hint="Add jobs to your workspace" />
        <StatCard label="High Matches" value="—" hint="View recommendations" />
        <StatCard label="Applications" value="—" hint="Phase 7" />
        <StatCard label="Interviews" value="—" hint="Phase 7" />
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h3 className="text-lg font-semibold">Recommended next step</h3>
        <p className="mt-2 max-w-2xl text-sm text-slate-500">
          Set your job preferences and save permitted public listings here. Calculate a local hybrid match from the Jobs page.
        </p>
        <Link
          to="/recommendations"
          className="mt-4 inline-flex rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
        >
          View recommendations
        </Link>
      </section>
    </div>
  );
}
