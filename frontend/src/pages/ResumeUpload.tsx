import { ChangeEvent, useEffect, useState } from "react";
import JobFilters, { DEFAULT_FILTERS } from "../components/JobFilters";
import JobMatchList, { PortalLinks, SourceNote } from "../components/JobMatchList";
import { ApiError } from "../services/api";
import {
  findJobsForResume,
  listResumes,
  parseResume,
  uploadResume,
  type Resume,
  type ResumeJobResults,
} from "../services/resumeService";

type Step = "idle" | "uploading" | "parsing" | "searching";

const stepLabels: Record<Exclude<Step, "idle">, string> = {
  uploading: "Uploading resume and extracting text...",
  parsing: "Reading your resume with AI (this can take a minute)...",
  searching: "Searching live job feeds for similar roles...",
};

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value));
}

function ParsedSummary({ resume }: { resume: Resume }) {
  const parsed = resume.parsed_data as {
    personal_information?: { name?: string | null; location?: string | null };
    experience?: { designation?: string | null; company?: string | null }[];
  } | null;
  if (!parsed) return null;
  const person = parsed.personal_information ?? {};
  const latest = parsed.experience?.[0];
  return (
    <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
      {[person.name, latest?.designation && `${latest.designation}${latest.company ? ` at ${latest.company}` : ""}`, person.location]
        .filter(Boolean)
        .join(" · ")}
    </p>
  );
}

function JobResults({ results }: { results: ResumeJobResults }) {
  return (
    <section className="space-y-4">
      <div>
        <h3 className="text-lg font-semibold">Jobs similar to your resume</h3>
        <p className="mt-1 text-sm text-slate-500">
          Ranked {results.matches.length} best of {results.searched_count} live listings from{" "}
          {results.providers.join(", ")}. Searched for: {results.search_terms.join(", ")}
          {results.location ? ` near ${results.location}` : ""}.
        </p>
        {results.skills.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {results.skills.slice(0, 24).map((skill) => (
              <span key={skill} className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                {skill}
              </span>
            ))}
          </div>
        )}
        {results.warnings.map((warning) => (
          <p key={warning} className="mt-2 text-xs text-amber-700">{warning}</p>
        ))}
      </div>

      {results.matches.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500 dark:border-slate-700">
          No similar jobs found right now. Try again later or add preferred roles in Preferences.
        </p>
      )}

      <PortalLinks links={results.portal_links} query={results.search_terms[0]} />
      <SourceNote sources={results.sources} />
      <JobMatchList matches={results.matches} />
    </section>
  );
}

export default function ResumeUpload() {
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [step, setStep] = useState<Step>("idle");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<ResumeJobResults | null>(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const busy = step !== "idle";

  async function refresh() {
    try {
      setResumes(await listResumes());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load resumes.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  function chooseFile(event: ChangeEvent<HTMLInputElement>) {
    setSelectedFile(event.target.files?.[0] ?? null);
    setMessage(null);
    setError(null);
  }

  function replaceResume(updated: Resume) {
    setResumes((current) => current.map((item) => (item.id === updated.id ? updated : item)));
  }

  async function searchJobs(resume: Resume) {
    setStep("searching");
    const found = await findJobsForResume(resume.id, filters);
    setResults(found);
    setMessage(`Found ${found.matches.length} jobs similar to ${resume.original_filename}.`);
  }

  async function parseAndSearch(resume: Resume) {
    setStep("parsing");
    const parsed = await parseResume(resume.id);
    replaceResume(parsed);
    await searchJobs(parsed);
  }

  async function run(action: () => Promise<void>, fallback: string) {
    setMessage(null);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : fallback);
      await refresh();
    } finally {
      setStep("idle");
    }
  }

  function handleUpload() {
    if (!selectedFile) return;
    run(async () => {
      setStep("uploading");
      setResults(null);
      const resume = await uploadResume(selectedFile);
      setResumes((current) => [resume, ...current]);
      setSelectedFile(null);
      if (!resume.text_extracted) {
        setError(resume.extraction_error || "Could not read text from this file.");
        return;
      }
      await parseAndSearch(resume);
    }, "Upload failed.");
  }

  return (
    <div className="mx-auto max-w-4xl space-y-8">
      <header>
        <h2 className="text-2xl font-semibold">Resume workspace</h2>
        <p className="mt-1 text-sm text-slate-500">
          Upload a PDF or DOCX. AI reads it, then we find live jobs similar to your experience and skills.
        </p>
      </header>

      <section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <label className="block flex-1 text-sm">
            <span className="mb-1 block font-medium">Resume file</span>
            <input
              type="file"
              accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
              onChange={chooseFile}
              disabled={busy}
              className="block w-full rounded-lg border border-slate-300 p-2 text-sm dark:border-slate-700 dark:bg-slate-950"
            />
            <span className="mt-1 block text-xs text-slate-500">PDF or DOCX, up to 10 MB.</span>
          </label>
          <button
            type="button"
            disabled={!selectedFile || busy}
            onClick={handleUpload}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {busy ? "Working..." : "Upload & find jobs"}
          </button>
        </div>
        <div className="mt-4 grid gap-3 sm:max-w-md sm:grid-cols-2">
          <JobFilters value={filters} onChange={setFilters} disabled={busy} />
        </div>
        {busy && (
          <div className="mt-4 flex items-center gap-3 text-sm text-brand-700 dark:text-brand-100" role="status">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
            {stepLabels[step as Exclude<Step, "idle">]}
          </div>
        )}
      </section>

      {message && <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>}
      {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      {results && <JobResults results={results} />}

      <section className="space-y-3">
        <h3 className="font-semibold">Uploaded resumes</h3>
        {loading && <p className="text-sm text-slate-500">Loading resumes...</p>}
        {!loading && resumes.length === 0 && (
          <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500 dark:border-slate-700">
            No resumes uploaded yet.
          </p>
        )}
        {resumes.map((resume) => (
          <article key={resume.id} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <h4 className="font-medium">{resume.original_filename}</h4>
                <p className="mt-1 text-xs text-slate-500">Version {resume.version} · {formatDate(resume.created_at)}</p>
              </div>
              <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium capitalize text-slate-700 dark:bg-slate-800 dark:text-slate-200">
                {resume.parse_status.replace("_", " ")}
              </span>
            </div>
            <ParsedSummary resume={resume} />
            {resume.extraction_error && <p className="mt-3 text-sm text-amber-700">{resume.extraction_error}</p>}
            {resume.extraction_warning && <p className="mt-3 text-sm text-amber-700">{resume.extraction_warning}</p>}
            {resume.parse_error && <p className="mt-3 text-sm text-red-600">{resume.parse_error}</p>}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm text-slate-500">
                {resume.text_extracted ? `${(resume.extracted_text ?? "").length.toLocaleString()} characters extracted` : "Text unavailable"}
              </p>
              <div className="flex gap-2">
                <button
                  type="button"
                  disabled={!resume.text_extracted || busy}
                  onClick={() => run(() => parseAndSearch(resume), "AI parsing failed.")}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  {resume.parse_status === "parsed" ? "Parse again" : "Parse with AI"}
                </button>
                <button
                  type="button"
                  disabled={resume.parse_status !== "parsed" || busy}
                  onClick={() => run(() => searchJobs(resume), "Job search failed.")}
                  className="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50 disabled:cursor-not-allowed disabled:opacity-50 dark:text-brand-100"
                >
                  Find similar jobs
                </button>
              </div>
            </div>
          </article>
        ))}
      </section>
    </div>
  );
}
