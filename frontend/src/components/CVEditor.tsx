import { useEffect, useState } from "react";
import { ApiError } from "../services/api";
import { downloadCV, regenerateCV, saveCV, type Application, type TailoredCV } from "../services/applicationService";

const inputClass = "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950";
const labelClass = "mb-1 block text-xs font-medium uppercase tracking-wide text-slate-500";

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
      setMessage("CV regenerated for this job. Review it before downloading.");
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
      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <h3 className="font-semibold">Tailored CV</h3>
        <p className="mt-2 text-sm text-slate-500">
          {error ? `The CV could not be generated: ${error}` : "Create a CV tailored to this job from your parsed resume."}
        </p>
        <button
          type="button"
          onClick={regenerate}
          disabled={busy !== null}
          className="mt-4 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          {busy === "regenerate" ? "Generating CV..." : "Generate CV with AI"}
        </button>
      </section>
    );
  }

  const update = (patch: Partial<TailoredCV>) => setCv({ ...cv, ...patch });

  return (
    <section className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h3 className="font-semibold">Tailored CV</h3>
          <p className="mt-1 text-sm text-slate-500">
            Reworded and reordered for this job using only your resume. Edit anything, then download.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => download("pdf")} disabled={busy !== null} className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50">
            {busy === "pdf" ? "Preparing..." : "Download PDF"}
          </button>
          <button type="button" onClick={() => download("docx")} disabled={busy !== null} className="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700 disabled:opacity-50 dark:text-brand-100">
            {busy === "docx" ? "Preparing..." : "Download Word"}
          </button>
        </div>
      </div>

      {message && <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>}
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      <div className="rounded-lg bg-slate-50 p-3 text-sm dark:bg-slate-800">
        <p className="font-semibold">{cv.name}</p>
        <p className="text-slate-500">{Object.values(cv.contact).filter(Boolean).join(" · ")}</p>
      </div>

      <label className="block">
        <span className={labelClass}>Headline</span>
        <input value={cv.headline} onChange={(event) => update({ headline: event.target.value })} className={inputClass} />
      </label>

      <label className="block">
        <span className={labelClass}>Professional summary</span>
        <textarea rows={4} value={cv.summary} onChange={(event) => update({ summary: event.target.value })} className={inputClass} />
      </label>

      <label className="block">
        <span className={labelClass}>Skills (comma separated, most relevant first)</span>
        <textarea rows={3} value={skillsText} onChange={(event) => setSkillsText(event.target.value)} className={inputClass} />
      </label>

      <div className="space-y-4">
        <span className={labelClass}>Experience</span>
        {cv.experience.map((item, index) => (
          <div key={`${item.company}-${index}`} className="rounded-lg border border-slate-200 p-4 dark:border-slate-700">
            <p className="text-sm font-semibold">
              {item.designation}
              {item.company ? ` – ${item.company}` : ""}
              <span className="ml-2 font-normal italic text-slate-500">{[item.start_date, item.end_date].filter(Boolean).join(" – ")}</span>
            </p>
            <textarea
              rows={Math.max(3, item.bullets.length + 1)}
              value={bulletTexts[index] ?? ""}
              onChange={(event) => {
                const next = [...bulletTexts];
                next[index] = event.target.value;
                setBulletTexts(next);
              }}
              className={`${inputClass} mt-2`}
            />
            <p className="mt-1 text-xs text-slate-400">One bullet per line.</p>
          </div>
        ))}
      </div>

      {cv.projects.length > 0 && (
        <div className="space-y-4">
          <span className={labelClass}>Projects</span>
          {cv.projects.map((item, index) => (
            <div key={`${item.name}-${index}`} className="rounded-lg border border-slate-200 p-4 dark:border-slate-700">
              <p className="text-sm font-semibold">
                {item.name}
                {item.technologies.length > 0 && <span className="ml-2 font-normal italic text-slate-500">({item.technologies.join(", ")})</span>}
              </p>
              <textarea
                rows={2}
                value={item.description}
                onChange={(event) => {
                  const projects = [...cv.projects];
                  projects[index] = { ...item, description: event.target.value };
                  update({ projects });
                }}
                className={`${inputClass} mt-2`}
              />
            </div>
          ))}
        </div>
      )}

      {cv.education.length > 0 && (
        <div>
          <span className={labelClass}>Education (from your resume)</span>
          {cv.education.map((item, index) => (
            <p key={index} className="text-sm">
              <strong>{[item.degree, item.specialization].filter(Boolean).join(", ")}</strong>
              {" — "}
              {[item.institution, [item.start_year, item.end_year].filter(Boolean).join(" – ")].filter(Boolean).join(" · ")}
            </p>
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-3 border-t border-slate-100 pt-4 dark:border-slate-800">
        <button type="button" onClick={save} disabled={busy !== null} className="rounded-lg border border-brand-600 px-4 py-2 text-sm font-medium text-brand-700 disabled:opacity-50 dark:text-brand-100">
          {busy === "save" ? "Saving..." : "Save CV"}
        </button>
        <button type="button" onClick={regenerate} disabled={busy !== null} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium disabled:opacity-50 dark:border-slate-700">
          {busy === "regenerate" ? "Regenerating..." : "Regenerate with AI"}
        </button>
      </div>
    </section>
  );
}
