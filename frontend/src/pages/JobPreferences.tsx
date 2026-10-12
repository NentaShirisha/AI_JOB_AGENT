import { FormEvent, useEffect, useState } from "react";
import PageHeader from "../components/PageHeader";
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

const PREF_LABELS = {
  minimum_salary: "Minimum salary",
  maximum_salary: "Maximum salary",
  minimum_experience: "Minimum experience (years)",
  maximum_experience: "Maximum experience (years)",
} as const;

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

  if (loading) return <p className="text-sm text-muted">Loading preferences...</p>;
  if (!preferences) return <p className="notice notice-error">{error || "We couldn't load your preferences. Please refresh the page."}</p>;

  const form = { ...emptyPreferences, ...preferences };
  return (
    <form onSubmit={save} className="page max-w-4xl">
      <PageHeader
        title="Preferences"
        description="What you're looking for. These shape your match scores and recommendations."
      />
      {message && <p className="notice notice-success">{message}</p>}
      {error && <p className="notice notice-error">{error}</p>}
      <section className="grid gap-4 card-pad sm:grid-cols-2">
        {([
          ["preferred_roles", "Preferred roles", listValue(form.preferred_roles)],
          ["preferred_locations", "Preferred locations", listValue(form.preferred_locations)],
          ["preferred_skills", "Preferred skills", listValue(form.preferred_skills)],
          ["excluded_companies", "Excluded companies", listValue(form.excluded_companies)],
        ] as const).map(([key, label, value]) => (
          <label key={key} className="block text-sm">
            <span className="label">{label}</span>
            <input
              className="input"
              value={value}
              placeholder="Separate items with commas"
              onChange={(event) => setPreferences({ ...form, [key]: parseList(event.target.value) })}
            />
          </label>
        ))}
        <label className="block">
          <span className="label">Work arrangement</span>
          <select
            className="input"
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
              <span className="label">{PREF_LABELS[key]}</span>
              <input
                type="number"
                min="0"
                step="0.1"
                className="input"
                value={form[key] ?? ""}
                onChange={(event) => setPreferences({ ...form, [key]: event.target.value || null })}
              />
            </label>
          ))}
        </div>
      </section>
      <button type="submit" disabled={saving} className="btn btn-primary">
        {saving ? "Saving..." : "Save preferences"}
      </button>
    </form>
  );
}
