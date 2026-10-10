import { FormEvent, useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { getCandidate, updateCandidate } from "../services/candidateService";
import type { Candidate, CandidateSkill, Education, Experience } from "../types/candidate";

const emptySkill = (): CandidateSkill => ({
  skill: "",
  category: "technical",
  proficiency: "",
});

const emptyExperience = (): Experience => ({
  company: "",
  designation: "",
  start_date: null,
  end_date: null,
  description: "",
  technologies: [],
});

const emptyEducation = (): Education => ({
  degree: "",
  institution: "",
  specialization: "",
  start_year: null,
  end_year: null,
});

export default function CandidateProfile() {
  const [candidate, setCandidate] = useState<Candidate | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getCandidate()
      .then(setCandidate)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load profile"))
      .finally(() => setLoading(false));
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!candidate) return;
    setSaving(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await updateCandidate(candidate);
      setCandidate(updated);
      setMessage("Profile saved.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Save failed.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <p className="text-slate-500">Loading profile…</p>;
  }

  if (!candidate) {
    return <p className="text-red-600">{error || "Profile unavailable."}</p>;
  }

  return (
    <form onSubmit={handleSubmit} className="mx-auto max-w-4xl space-y-8">
      <div>
        <h2 className="text-2xl font-semibold">Candidate profile</h2>
        <p className="mt-1 text-sm text-slate-500">
          Structured profile used for matching and application preparation (never auto-invented).
        </p>
      </div>

      <section className="grid gap-4 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2">
        {(
          [
            ["full_name", "Full name"],
            ["email", "Email"],
            ["phone", "Phone"],
            ["location", "Location"],
            ["linkedin_url", "LinkedIn URL"],
            ["github_url", "GitHub URL"],
            ["portfolio_url", "Portfolio URL"],
            ["current_designation", "Current designation"],
            ["current_company", "Current company"],
            ["years_of_experience", "Years of experience"],
          ] as const
        ).map(([key, label]) => (
          <label key={key} className="block text-sm">
            <span className="mb-1 block font-medium">{label}</span>
            <input
              className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={String(candidate[key] ?? "")}
              onChange={(e) =>
                setCandidate({ ...candidate, [key]: e.target.value })
              }
            />
          </label>
        ))}
      </section>

      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Skills</h3>
          <button
            type="button"
            className="text-sm text-brand-600"
            onClick={() =>
              setCandidate({ ...candidate, skills: [...candidate.skills, emptySkill()] })
            }
          >
            + Add skill
          </button>
        </div>
        {candidate.skills.map((skill, index) => (
          <div key={skill.id ?? index} className="grid gap-2 sm:grid-cols-3">
            <input
              placeholder="Skill"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={skill.skill}
              onChange={(e) => {
                const skills = [...candidate.skills];
                skills[index] = { ...skill, skill: e.target.value };
                setCandidate({ ...candidate, skills });
              }}
            />
            <input
              placeholder="Category"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={skill.category}
              onChange={(e) => {
                const skills = [...candidate.skills];
                skills[index] = { ...skill, category: e.target.value };
                setCandidate({ ...candidate, skills });
              }}
            />
            <input
              placeholder="Proficiency"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={skill.proficiency}
              onChange={(e) => {
                const skills = [...candidate.skills];
                skills[index] = { ...skill, proficiency: e.target.value };
                setCandidate({ ...candidate, skills });
              }}
            />
          </div>
        ))}
      </section>

      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Experience</h3>
          <button
            type="button"
            className="text-sm text-brand-600"
            onClick={() =>
              setCandidate({
                ...candidate,
                experiences: [...candidate.experiences, emptyExperience()],
              })
            }
          >
            + Add experience
          </button>
        </div>
        {candidate.experiences.map((exp, index) => (
          <div key={exp.id ?? index} className="grid gap-2 border-t border-slate-100 pt-3 dark:border-slate-800">
            <input
              placeholder="Company"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={exp.company}
              onChange={(e) => {
                const experiences = [...candidate.experiences];
                experiences[index] = { ...exp, company: e.target.value };
                setCandidate({ ...candidate, experiences });
              }}
            />
            <input
              placeholder="Designation"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={exp.designation}
              onChange={(e) => {
                const experiences = [...candidate.experiences];
                experiences[index] = { ...exp, designation: e.target.value };
                setCandidate({ ...candidate, experiences });
              }}
            />
            <textarea
              placeholder="Description"
              rows={3}
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={exp.description}
              onChange={(e) => {
                const experiences = [...candidate.experiences];
                experiences[index] = { ...exp, description: e.target.value };
                setCandidate({ ...candidate, experiences });
              }}
            />
          </div>
        ))}
      </section>

      <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Education</h3>
          <button
            type="button"
            className="text-sm text-brand-600"
            onClick={() =>
              setCandidate({
                ...candidate,
                education: [...candidate.education, emptyEducation()],
              })
            }
          >
            + Add education
          </button>
        </div>
        {candidate.education.map((edu, index) => (
          <div key={edu.id ?? index} className="grid gap-2 sm:grid-cols-2">
            <input
              placeholder="Degree"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={edu.degree}
              onChange={(e) => {
                const education = [...candidate.education];
                education[index] = { ...edu, degree: e.target.value };
                setCandidate({ ...candidate, education });
              }}
            />
            <input
              placeholder="Institution"
              className="rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950"
              value={edu.institution}
              onChange={(e) => {
                const education = [...candidate.education];
                education[index] = { ...edu, institution: e.target.value };
                setCandidate({ ...candidate, education });
              }}
            />
          </div>
        ))}
      </section>

      {message ? (
        <p className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-800 dark:bg-emerald-950/30 dark:text-emerald-200">
          {message}
        </p>
      ) : null}
      {error ? (
        <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950/40 dark:text-red-300">
          {error}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={saving}
        className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-60"
      >
        {saving ? "Saving…" : "Save profile"}
      </button>
    </form>
  );
}
