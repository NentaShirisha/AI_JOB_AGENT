import { useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { downloadCV, regenerateCV, saveCV, type Application, type TailoredCV } from "../services/applicationService";


const lines = (value: string) => value.split("\n").map((line) => line.trim()).filter(Boolean);
const commaList = (value: string) => value.split(",").map((item) => item.trim()).filter(Boolean);

export default function CVEditor({
  application,
  onChange,
}: {
  application: Application;
  onChange: (application: Application) => void;
}) {
  const saved = application.preparation_data.tailored_cv ?? null;
  const [cv, setCv] = useState<TailoredCV | null>(saved);
  // Skills and bullets are edited as plain text and turned into lists when saving.
  const [skillsText, setSkillsText] = useState(saved?.skills.join(", ") ?? "");
  const [bulletTexts, setBulletTexts] = useState<string[]>(saved?.experience.map((item) => item.bullets.join("\n")) ?? []);
  const [busy, setBusy] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(application.preparation_data.cv_error || null);

  useEffect(() => {
    const next = application.preparation_data.tailored_cv ?? null;
    setCv(next);
    setSkillsText(next?.skills.join(", ") ?? "");
    setBulletTexts(next?.experience.map((item) => item.bullets.join("\n")) ?? []);
  }, [application.preparation_data.tailored_cv]);

  function currentCv(): TailoredCV | null {
    if (!cv) return null;
    return {
      ...cv,
      skills: commaList(skillsText),
      experience: cv.experience.map((item, index) => ({ ...item, bullets: lines(bulletTexts[index] ?? "") })),
    };
  }

  async function run(label: string, action: () => Promise<void>) {
    setBusy(label);
    setMessage(null);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(null);
    }
  }

  const regenerate = () =>
    run("regenerate", async () => {
      onChange(await regenerateCV(application.id));
      setMessage("A fresh version is ready. Read it through before downloading.");
    });

  const save = () =>
    run("save", async () => {
      const edited = currentCv();
      if (!edited) return;
      onChange(await saveCV(application.id, edited));
      setMessage("CV saved.");
    });

  const download = (type: "pdf" | "docx") =>
    run(type, async () => {
      const edited = currentCv();
      if (edited) onChange(await saveCV(application.id, edited)); // download exactly what is on screen
      await downloadCV(application.id, type);
    });

  if (!cv) {
    return (
      <section className="card-pad">
        <h2 className="section-title">CV for this job</h2>
        <p className="mt-1.5 text-sm text-muted">
          {error ? "We couldn't write the CV just now. Please try again in a moment." : "A version of your CV rewritten for this job, using only facts from your resume."}
        </p>
        <button type="button" onClick={regenerate} disabled={busy !== null} className="btn btn-primary mt-4">
          {busy === "regenerate" ? "Writing your CV…" : "Write CV for this job"}
        </button>
      </section>
    );
  }

  const update = (patch: Partial<TailoredCV>) => setCv({ ...cv, ...patch });
  const contact = Object.values(cv.contact).filter(Boolean).join(" · ");

  return (
    <section className="card">
      <div className="flex flex-col gap-3 border-b border-line px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <h2 className="section-title">CV for this job</h2>
          <p className="mt-0.5 text-sm text-muted">Reworded and reordered for this role. Your facts stay exactly as they are.</p>
        </div>
        <div className="flex shrink-0 gap-2">
          <button type="button" onClick={() => download("pdf")} disabled={busy !== null} className="btn btn-primary btn-sm">
            {busy === "pdf" ? "Preparing…" : "Download PDF"}
          </button>
          <button type="button" onClick={() => download("docx")} disabled={busy !== null} className="btn btn-secondary btn-sm">
            {busy === "docx" ? "Preparing…" : "Download Word"}
          </button>
        </div>
      </div>

      <div className="space-y-6 px-5 py-5 sm:px-6">
        {message && <p className="notice notice-success">{message}</p>}
        {error && <p className="notice notice-error">{error}</p>}

        <div>
          <p className="font-serif text-xl font-semibold">{cv.name}</p>
          {contact && <p className="mt-0.5 text-[13px] text-muted">{contact}</p>}
        </div>

        <label className="block">
          <span className="label">Headline</span>
          <input value={cv.headline} onChange={(event) => update({ headline: event.target.value })} className="input" />
        </label>

        <label className="block">
          <span className="label">Summary</span>
          <textarea rows={4} value={cv.summary} onChange={(event) => update({ summary: event.target.value })} className="input" />
        </label>

        <label className="block">
          <span className="label">Skills</span>
          <textarea rows={3} value={skillsText} onChange={(event) => setSkillsText(event.target.value)} className="input" />
          <span className="hint">Separated by commas. The most relevant ones for this job come first.</span>
        </label>

        <div className="space-y-4">
          <p className="label mb-0">Experience</p>
          {cv.experience.map((item, index) => (
            <div key={`${item.company}-${index}`}>
              <div className="flex flex-wrap items-baseline justify-between gap-x-4">
                <p className="text-sm font-medium">
                  {item.designation}
                  {item.company && <span className="font-normal text-muted"> · {item.company}</span>}
                </p>
                <p className="text-xs text-faint">{[item.start_date, item.end_date].filter(Boolean).join(" – ")}</p>
              </div>
              <textarea
                rows={Math.max(3, item.bullets.length + 1)}
                value={bulletTexts[index] ?? ""}
                onChange={(event) => {
                  const next = [...bulletTexts];
                  next[index] = event.target.value;
                  setBulletTexts(next);
                }}
                className="input mt-2"
              />
            </div>
          ))}
          <p className="hint">One bullet per line.</p>
        </div>

        {cv.projects.length > 0 && (
          <div className="space-y-4">
            <p className="label mb-0">Projects</p>
            {cv.projects.map((item, index) => (
              <div key={`${item.name}-${index}`}>
                <p className="text-sm font-medium">
                  {item.name}
                  {item.technologies.length > 0 && <span className="font-normal text-muted"> · {item.technologies.join(", ")}</span>}
                </p>
                <textarea
                  rows={2}
                  value={item.description}
                  onChange={(event) => {
                    const projects = [...cv.projects];
                    projects[index] = { ...item, description: event.target.value };
                    update({ projects });
                  }}
                  className="input mt-2"
                />
              </div>
            ))}
          </div>
        )}

        {cv.education.length > 0 && (
          <div>
            <p className="label">Education</p>
            {cv.education.map((item, index) => (
              <p key={index} className="text-sm">
                {[item.degree, item.specialization].filter(Boolean).join(", ")}
                <span className="text-muted">
                  {" · "}
                  {[item.institution, [item.start_year, item.end_year].filter(Boolean).join(" – ")].filter(Boolean).join(" · ")}
                </span>
              </p>
            ))}
            <p className="hint">Copied from your resume. Edit it on your profile if anything is wrong.</p>
          </div>
        )}
      </div>

      <div className="flex flex-wrap gap-2 border-t border-line px-5 py-4 sm:px-6">
        <button type="button" onClick={save} disabled={busy !== null} className="btn btn-secondary btn-sm">
          {busy === "save" ? "Saving…" : "Save CV"}
        </button>
        <button type="button" onClick={regenerate} disabled={busy !== null} className="btn btn-ghost btn-sm">
          {busy === "regenerate" ? "Rewriting…" : "Rewrite with AI"}
        </button>
      </div>
    </section>
  );
}
