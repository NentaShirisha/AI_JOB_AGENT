import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import CVEditor from "../components/CVEditor";
import PageHeader from "../components/PageHeader";
import { ApiError } from "../services/api";
import { approveApplication, assistApplication, listApplications, prepareApplication, updateApplication, type Application } from "../services/applicationService";
import { STATUS_LABELS } from "./Applications";

export default function ApplicationReview({ prepare = false }: { prepare?: boolean }) {
  const { applicationId, jobId } = useParams();
  const navigate = useNavigate();
  const [application, setApplication] = useState<Application | null>(null);
  const [questionDraft, setQuestionDraft] = useState("");
  const [coverLetter, setCoverLetter] = useState("");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (prepare || !applicationId) return;
    listApplications().then((items) => {
      const found = items.find((item) => item.id === Number(applicationId));
      if (found) { setApplication(found); setCoverLetter(found.cover_letter); setNotes(found.notes); }
    }).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load application."));
  }, [applicationId, prepare]);

  async function generate(event: FormEvent) {
    event.preventDefault();
    if (!jobId) return;
    setSaving(true); setError(null); setMessage(null);
    try {
      const questions = questionDraft.split("\n").map((item) => item.trim()).filter(Boolean);
      const result = await prepareApplication(Number(jobId), questions);
      setApplication(result); setCoverLetter(result.cover_letter); setMessage("Your draft is ready. Read it through and edit anything before approving.");
      navigate(`/applications/${result.id}`, { replace: true });
    } catch (err) { setError(err instanceof ApiError ? err.message : "Could not prepare application."); }
    finally { setSaving(false); }
  }

  async function save() {
    if (!application) return;
    setSaving(true); setError(null);
    try {
      const result = await updateApplication(application.id, { cover_letter: coverLetter, notes, questions: application.questions });
      setApplication(result); setMessage("Saved.");
    } catch (err) { setError(err instanceof ApiError ? err.message : "Could not save draft."); }
    finally { setSaving(false); }
  }

  async function approve() {
    if (!application) return;
    setSaving(true); setError(null);
    try { setApplication(await approveApplication(application.id)); setMessage("Approved. When you are ready, open the job posting and apply there."); }
    catch (err) { setError(err instanceof ApiError ? err.message : "Could not approve application."); }
    finally { setSaving(false); }
  }

  async function openListing() {
    if (!application) return;
    setSaving(true); setError(null);
    try {
      const result = await assistApplication(application.id);
      if (!result.opened && result.url) window.open(result.url, "_blank", "noopener,noreferrer");
      setMessage(result.warning);
    } catch (err) { setError(err instanceof ApiError ? err.message : "Could not open listing."); }
    finally { setSaving(false); }
  }

  if (prepare) {
    return (
      <form onSubmit={generate} className="mx-auto w-full max-w-3xl space-y-8">
        <PageHeader
          title="Prepare your application"
          description="We'll write a cover letter, a CV tailored to this job, and answers to any questions, using only facts from your resume."
        />
        <label className="block">
          <span className="label">Application questions <span className="font-normal text-muted">(optional)</span></span>
          <textarea
            value={questionDraft}
            onChange={(event) => setQuestionDraft(event.target.value)}
            rows={6}
            placeholder={"One question per line, for example:\nWhy do you want to work here?\nDescribe a project you're proud of."}
            className="input"
          />
          <span className="hint">Copy these from the application form if it asks any.</span>
        </label>
        {error && <p className="notice notice-error">{error}</p>}
        <div className="flex items-center gap-3">
          <button disabled={saving} className="btn btn-primary">
            {saving ? "Writing your CV and cover letter…" : "Prepare CV & cover letter"}
          </button>
          {saving && <span className="spinner text-muted" />}
        </div>
      </form>
    );
  }

  if (!application) {
    return <p className="text-sm text-muted">{error || "Loading application…"}</p>;
  }

  const tips = [
    ...(application.preparation_data.resume_suggestions || []),
    ...(application.preparation_data.skills_to_highlight || []).map((item) => `Highlight ${item}`),
  ];

  return (
    <div className="mx-auto w-full max-w-4xl space-y-8">
      <div>
        <Link to="/applications" className="text-sm text-muted hover:text-ink">← Applications</Link>
        <div className="mt-3">
          <PageHeader
            title={application.job_title}
            description={<>{application.company} · <span className="text-ink">{STATUS_LABELS[application.status] ?? application.status}</span></>}
            actions={
              <>
                <button type="button" onClick={save} disabled={saving} className="btn btn-secondary">Save edits</button>
                {application.status === "ready_for_review" && (
                  <button type="button" onClick={approve} disabled={saving} className="btn btn-primary">Approve</button>
                )}
                {application.status === "approved" && (
                  <button type="button" onClick={openListing} disabled={saving} className="btn btn-primary">Open job posting ↗</button>
                )}
              </>
            }
          />
        </div>
      </div>

      {message && <p className="notice notice-success">{message}</p>}
      {error && <p className="notice notice-error">{error}</p>}

      <section className="card-pad">
        <h2 className="section-title">Cover letter</h2>
        <textarea value={coverLetter} onChange={(event) => setCoverLetter(event.target.value)} rows={14} className="input mt-3 leading-relaxed" />
      </section>

      <CVEditor application={application} onChange={setApplication} />

      {application.questions.length > 0 && (
        <section className="space-y-3">
          <h2 className="section-title">Answers</h2>
          {application.questions.map((question, index) => (
            <div key={question.id} className="card-pad">
              <p className="text-sm font-medium">{question.question}</p>
              <textarea
                value={question.candidate_answer || question.generated_answer}
                onChange={(event) => {
                  const questions = [...application.questions];
                  questions[index] = { ...question, candidate_answer: event.target.value };
                  setApplication({ ...application, questions });
                }}
                rows={5}
                className="input mt-3"
              />
            </div>
          ))}
        </section>
      )}

      {tips.length > 0 && (
        <section className="card-pad">
          <h2 className="section-title">Tips for this application</h2>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-muted">
            {tips.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </section>
      )}

      <p className="text-xs text-faint">Nothing is sent to employers automatically. You submit on the job site yourself.</p>
    </div>
  );
}
