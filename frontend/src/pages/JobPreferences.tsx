import { FormEvent, useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { getJobPreferences, updateJobPreferences, type JobPreference } from "../services/jobService";

const emptyPreferences: Omit<JobPreference, "id" | "created_at" | "updated_at"> = {
  preferred_roles: [],
  preferred_locations: [],
  remote_preference: "any",
  minimum_salary: null,
  maximum_salary: null,
  minimum_experience: null,
  maximum_experience: null,
  preferred_skills: [],
  excluded_companies: [],
};

function listValue(values: string[]) {
  return values.join(", ");
}

function parseList(value: string) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

export default function JobPreferences() {
  const [preferences, setPreferences] = useState<JobPreference | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getJobPreferences()
      .then(setPreferences)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load preferences."))
      .finally(() => setLoading(false));
  }, []);

  async function save(event: FormEvent) {
    event.preventDefault();
    if (!preferences) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      setPreferences(await updateJobPreferences(preferences));
      setMessage("Job preferences saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save preferences.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) return <p className="text-slate-500">Loading preferences...</p>;
  if (!preferences) return <p className="text-red-600">{error || "Preferences unavailable."}</p>;

  const form = { ...emptyPreferences, ...preferences };
  return (
    <form onSubmit={save} className="mx-auto max-w-4xl space-y-8">
      <header>
        <h2 className="text-2xl font-semibold">Job preferences</h2>
        <p className="mt-1 text-sm text-slate-500">Set the signals used later for job matching and recommendations.</p>
      </header>
      {message && <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>}
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <section className="grid gap-4 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2">
        {([
          ["preferred_roles", "Preferred roles", listValue(form.preferred_roles)],
          ["preferred_locations", "Preferred locations", listValue(form.preferred_locations)],
          ["preferred_skills", "Preferred skills", listValue(form.preferred_skills)],
          ["excluded_companies", "Excluded companies", listValue(form.excluded_companies)],
        ] as const).map(([key, label, value]) => (
          <label key={key} className="block text-sm">
            <span className="mb-1 block font-medium">{label}</span>
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={value}
              placeholder="Separate items with commas"
              onChange={(event) => setPreferences({ ...form, [key]: parseList(event.target.value) })}
            />
          </label>
        ))}
        <label className="block text-sm">
          <span className="mb-1 block font-medium">Work arrangement</span>
          <select
            className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
            value={form.remote_preference}
            onChange={(event) => setPreferences({ ...form, remote_preference: event.target.value as JobPreference["remote_preference"] })}
          >
            <option value="any">Any</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">On-site</option>
          </select>
        </label>
        <div className="grid grid-cols-2 gap-3">
          {(["minimum_salary", "maximum_salary", "minimum_experience", "maximum_experience"] as const).map((key) => (
            <label key={key} className="block text-sm">
              <span className="mb-1 block font-medium">{key.replace(/_/g, " ")}</span>
              <input
                type="number"
                min="0"
                step="0.1"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
                value={form[key] ?? ""}
                onChange={(event) => setPreferences({ ...form, [key]: event.target.value || null })}
              />
            </label>
          ))}
        </div>
      </section>
      <button type="submit" disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50">
        {saving ? "Saving..." : "Save preferences"}
      </button>
    </form>
  );
}
