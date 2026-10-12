import { ChangeEvent, useEffect, useState } from "react";
import JobFilters, { DEFAULT_FILTERS } from "../components/JobFilters";
import JobMatchList, { PortalLinks } from "../components/JobMatchList";
import PageHeader from "../components/PageHeader";
import { ApiError } from "../services/api";
import {
  findJobsForResume,
  getSavedJobsForResume,
  listResumes,
  parseResume,
  uploadResume,
  type Resume,
  type ResumeJobResults,
} from "../services/resumeService";

type Step = "idle" | "uploading" | "parsing" | "searching";

const steps: { key: Exclude<Step, "idle">; label: string }[] = [
  { key: "uploading", label: "Upload and extract text" },
  { key: "parsing", label: "Read your resume with AI" },
  { key: "searching", label: "Find jobs that fit" },
];

const statusText: Record<Resume["parse_status"], string> = {
  not_started: "Not read yet",
  parsing: "Reading…",
  parsed: "Ready",
  failed: "Could not read",
};

function timeAgo(value?: string | null) {
  if (!value) return "";
  const minutes = Math.round((Date.now() - new Date(value).getTime()) / 60_000);
  if (Number.isNaN(minutes)) return "";
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  return days === 1 ? "yesterday" : `${days} days ago`;
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium" }).format(new Date(value));
}

function parsedSummary(resume: Resume) {
  const parsed = resume.parsed_data as {
    personal_information?: { name?: string | null; location?: string | null };
    experience?: { designation?: string | null; company?: string | null }[];
  } | null;
  if (!parsed) return "";
  const person = parsed.personal_information ?? {};
  const latest = parsed.experience?.[0];
  return [person.name, latest?.designation && `${latest.designation}${latest.company ? ` at ${latest.company}` : ""}`, person.location]
    .filter(Boolean)
    .join(" · ");
}

function Progress({ step }: { step: Step }) {
  const current = steps.findIndex((item) => item.key === step);
  return (
    <ol className="mt-5 grid gap-2 sm:grid-cols-3" role="status">
      {steps.map((item, index) => {
        const state = index < current ? "done" : index === current ? "active" : "todo";
        return (
          <li key={item.key} className={`flex items-center gap-2 text-sm ${state === "todo" ? "text-faint" : "text-ink"}`}>
            {state === "active" ? (
              <span className="spinner text-accent" />
            ) : (
              <span className={`flex h-4 w-4 items-center justify-center rounded-full text-[10px] ${state === "done" ? "bg-accent text-on-accent" : "border border-line-strong"}`}>
                {state === "done" ? "✓" : ""}
              </span>
            )}
            {item.label}
          </li>
        );
      })}
    </ol>
  );
}

function JobResults({
  results,
  resumeName,
  onSearchAgain,
  busy,
}: {
  results: ResumeJobResults;
  resumeName?: string;
  onSearchAgain?: () => void;
  busy: boolean;
}) {
  return (
    <section className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h2 className="section-title">Jobs that fit your resume</h2>
          <p className="mt-1 text-sm text-muted">
            Searched for {results.search_terms.join(", ")}
            {results.location ? ` near ${results.location}` : ""}. Best {results.matches.length} of {results.searched_count} openings.
          </p>
          {(results.searched_at || resumeName) && (
            <p className="mt-0.5 text-xs text-faint">
              {[resumeName, results.searched_at && `searched ${timeAgo(results.searched_at)}`].filter(Boolean).join(" · ")}
            </p>
          )}
        </div>
        {onSearchAgain && (
          <button type="button" onClick={onSearchAgain} disabled={busy} className="btn btn-secondary btn-sm shrink-0">
            Search again
          </button>
        )}
      </div>
      {results.skills.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          <span className="mr-1 text-xs text-muted">Skills we read:</span>
          {results.skills.slice(0, 20).map((skill) => (
            <span key={skill} className="tag">{skill}</span>
          ))}
        </div>
      )}
      <PortalLinks links={results.portal_links} query={results.search_terms[0]} />
      {results.matches.length === 0 ? (
        <p className="empty">No similar jobs right now. Try a longer “Date posted” range, or add preferred roles in Preferences.</p>
      ) : (
        <JobMatchList matches={results.matches} />
      )}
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
  const [resultsResume, setResultsResume] = useState<Resume | null>(null);
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const busy = step !== "idle";

  async function refresh() {
    try {
      const items = await listResumes();
      setResumes(items);
      return items;
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load resumes.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh().then(async (items) => {
      const latest = items?.find((item) => item.parse_status === "parsed");
      if (!latest) return;
      const saved = await getSavedJobsForResume(latest.id).catch(() => null);
      if (!saved) return;
      setResults((current) => current ?? saved);
      setResultsResume((current) => current ?? latest);
      setFilters((current) => ({ ...current, ...saved.filters }));
    });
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
    setResultsResume(resume);
    setMessage(`Found ${found.matches.length} jobs that fit ${resume.original_filename}.`);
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
    <div className="page">
      <PageHeader
        title="Resume"
        description="Upload a PDF or Word file. We read it once to build your profile, then look for jobs that fit."
      />

      <section className="card-pad">
        <label
          className={`flex cursor-pointer flex-col items-center justify-center rounded border border-dashed px-6 py-10 text-center transition-colors ${
            selectedFile ? "border-accent bg-accent-soft/50" : "border-line-strong hover:bg-subtle"
          } ${busy ? "pointer-events-none opacity-60" : ""}`}
        >
          <input
            type="file"
            className="sr-only"
            accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            onChange={chooseFile}
            disabled={busy}
          />
          {selectedFile ? (
            <>
              <span className="text-sm font-medium">{selectedFile.name}</span>
              <span className="mt-1 text-xs text-muted">{(selectedFile.size / 1024).toFixed(0)} KB · click to choose a different file</span>
            </>
          ) : (
            <>
              <span className="text-sm font-medium">Choose your resume</span>
              <span className="mt-1 text-xs text-muted">PDF or DOCX, up to 10 MB</span>
            </>
          )}
        </label>

        <div className="mt-5 grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <JobFilters value={filters} onChange={setFilters} disabled={busy} />
          <button type="button" disabled={!selectedFile || busy} onClick={handleUpload} className="btn btn-primary">
            {busy ? "Working…" : "Upload and find jobs"}
          </button>
        </div>
        {busy && <Progress step={step} />}
      </section>

      {message && <p className="notice notice-success">{message}</p>}
      {error && <p className="notice notice-error">{error}</p>}

      {results && (
        <JobResults
          results={results}
          resumeName={resultsResume?.original_filename}
          busy={busy}
          onSearchAgain={resultsResume ? () => run(() => searchJobs(resultsResume), "Job search failed.") : undefined}
        />
      )}

      <section className="space-y-3">
        <h2 className="section-title">Your resumes</h2>
        {loading && <p className="text-sm text-muted">Loading…</p>}
        {!loading && resumes.length === 0 && <p className="empty">No resumes yet. Upload one above to get started.</p>}
        {resumes.length > 0 && (
          <ul className="card divide-y divide-line">
            {resumes.map((resume) => (
              <li key={resume.id} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <p className="truncate text-sm font-medium">{resume.original_filename}</p>
                    <span className={resume.parse_status === "parsed" ? "tag tag-good" : resume.parse_status === "failed" ? "tag tag-warn" : "tag"}>
                      {statusText[resume.parse_status]}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-muted">
                    Version {resume.version} · {formatDate(resume.created_at)}
                    {parsedSummary(resume) && ` · ${parsedSummary(resume)}`}
                  </p>
                  {(resume.extraction_error || resume.extraction_warning || resume.parse_error) && (
                    <p className="mt-1 text-xs text-danger">{resume.extraction_error || resume.extraction_warning || resume.parse_error}</p>
                  )}
                </div>
                <div className="flex shrink-0 gap-2">
                  <button
                    type="button"
                    disabled={!resume.text_extracted || busy}
                    onClick={() => run(() => parseAndSearch(resume), "Reading the resume failed.")}
                    className="btn btn-ghost btn-sm"
                  >
                    {resume.parse_status === "parsed" ? "Read again" : "Read with AI"}
                  </button>
                  <button
                    type="button"
                    disabled={resume.parse_status !== "parsed" || busy}
                    onClick={() => run(() => searchJobs(resume), "Job search failed.")}
                    className="btn btn-secondary btn-sm"
                  >
                    Find matching jobs
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
