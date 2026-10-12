import { FormEvent, useEffect, useState } from "react";
import DeleteAccount from "../components/DeleteAccount";
import PageHeader from "../components/PageHeader";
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
    return <p className="text-sm text-muted">Loading profile…</p>;
  }

  if (!candidate) {
    return <p className="notice notice-error">{error || "We couldn't load your profile. Please refresh the page."}</p>;
  }

  return (
    <div className="page max-w-4xl">
    <form onSubmit={handleSubmit} className="space-y-8">
      <PageHeader
        title="Profile"
        description="Filled in from your resume. Everything here is used for matching and for your CVs, so keep it accurate."
        actions={<button type="submit" disabled={saving} className="btn btn-primary">{saving ? "Saving…" : "Save profile"}</button>}
      />

      <section className="grid gap-4 card-pad sm:grid-cols-2">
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
            <span className="label">{label}</span>
            <input
              className="input"
              value={String(candidate[key] ?? "")}
              onChange={(e) =>
                setCandidate({ ...candidate, [key]: e.target.value })
              }
            />
          </label>
        ))}
      </section>

      <section className="space-y-3 card-pad">
        <div className="flex items-center justify-between">
          <h2 className="section-title">Skills</h2>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() =>
              setCandidate({ ...candidate, skills: [...candidate.skills, emptySkill()] })
            }
          >
            Add skill
          </button>
        </div>
        {candidate.skills.map((skill, index) => (
          <div key={skill.id ?? index} className="grid gap-2 sm:grid-cols-3">
            <input
              placeholder="Skill"
              className="input"
              value={skill.skill}
              onChange={(e) => {
                const skills = [...candidate.skills];
                skills[index] = { ...skill, skill: e.target.value };
                setCandidate({ ...candidate, skills });
              }}
            />
            <input
              placeholder="Category"
              className="input"
              value={skill.category}
              onChange={(e) => {
                const skills = [...candidate.skills];
                skills[index] = { ...skill, category: e.target.value };
                setCandidate({ ...candidate, skills });
              }}
            />
            <input
              placeholder="Proficiency"
              className="input"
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

      <section className="space-y-3 card-pad">
        <div className="flex items-center justify-between">
          <h2 className="section-title">Experience</h2>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() =>
              setCandidate({
                ...candidate,
                experiences: [...candidate.experiences, emptyExperience()],
              })
            }
          >
            Add experience
          </button>
        </div>
        {candidate.experiences.map((exp, index) => (
          <div key={exp.id ?? index} className="grid gap-2 border-t border-line pt-4">
            <input
              placeholder="Company"
              className="input"
              value={exp.company}
              onChange={(e) => {
                const experiences = [...candidate.experiences];
                experiences[index] = { ...exp, company: e.target.value };
                setCandidate({ ...candidate, experiences });
              }}
            />
            <input
              placeholder="Designation"
              className="input"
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
              className="input"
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

      <section className="space-y-3 card-pad">
        <div className="flex items-center justify-between">
          <h2 className="section-title">Education</h2>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            onClick={() =>
              setCandidate({
                ...candidate,
                education: [...candidate.education, emptyEducation()],
              })
            }
          >
            Add education
          </button>
        </div>
        {candidate.education.map((edu, index) => (
          <div key={edu.id ?? index} className="grid gap-2 sm:grid-cols-2">
            <input
              placeholder="Degree"
              className="input"
              value={edu.degree}
              onChange={(e) => {
                const education = [...candidate.education];
                education[index] = { ...edu, degree: e.target.value };
                setCandidate({ ...candidate, education });
              }}
            />
            <input
              placeholder="Institution"
              className="input"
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
        <p className="notice notice-success">
          {message}
        </p>
      ) : null}
      {error ? (
        <p className="notice notice-error">
          {error}
        </p>
      ) : null}

      <button
        type="submit"
        disabled={saving}
        className="btn btn-primary"
      >
        {saving ? "Saving…" : "Save profile"}
      </button>
    </form>

    <DeleteAccount />
    </div>
  );
}
