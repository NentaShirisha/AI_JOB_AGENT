import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import CVEditor from "../components/CVEditor";
import { ApiError } from "../services/api";
import { approveApplication, assistApplication, listApplications, prepareApplication, updateApplication, type Application } from "../services/applicationService";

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
      setApplication(result); setCoverLetter(result.cover_letter); setMessage("Draft prepared. Review every field before approval.");
      navigate(`/applications/${result.id}`, { replace: true });
    } catch (err) { setError(err instanceof ApiError ? err.message : "Could not prepare application."); }
    finally { setSaving(false); }
  }

  async function save() {
    if (!application) return;
    setSaving(true); setError(null);
    try {
      const result = await updateApplication(application.id, { cover_letter: coverLetter, notes, questions: application.questions });
      setApplication(result); setMessage("Application draft saved.");
    } catch (err) { setError(err instanceof ApiError ? err.message : "Could not save draft."); }
    finally { setSaving(false); }
  }

  async function approve() {
    if (!application) return;
    setSaving(true); setError(null);
    try { setApplication(await approveApplication(application.id)); setMessage("Approved for the next manual step. No application was submitted automatically."); }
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

  if (prepare) return <form onSubmit={generate} className="mx-auto max-w-3xl space-y-6"><header><h2 className="text-2xl font-semibold">Prepare application</h2><p className="mt-1 text-sm text-slate-500">The AI writes a cover letter, a CV tailored to this job, and answers, using only your profile and parsed resume.</p></header><label className="block text-sm"><span className="mb-1 block font-medium">Application questions</span><textarea value={questionDraft} onChange={(event) => setQuestionDraft(event.target.value)} rows={8} placeholder="One question per line" className="w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" /></label>{error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}<button disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">{saving ? "Preparing CV & cover letter..." : "Prepare CV & cover letter"}</button></form>;

  if (!application) return <p className="text-slate-500">{error || "Loading application..."}</p>;
  return <div className="mx-auto max-w-4xl space-y-6"><header><div className="flex items-center justify-between gap-3"><div><h2 className="text-2xl font-semibold">Review application</h2><p className="mt-1 text-sm text-slate-500">{application.job_title} at {application.company} · <span className="capitalize">{application.status.replace(/_/g, " ")}</span></p></div><Link to="/applications" className="text-sm text-brand-700">All applications</Link></div></header>{message && <p className="rounded-lg bg-emerald-50 p-3 text-sm text-emerald-700">{message}</p>}{error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}<section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"><h3 className="font-semibold">Cover letter</h3><textarea value={coverLetter} onChange={(event) => setCoverLetter(event.target.value)} rows={12} className="mt-3 w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" /></section><CVEditor application={application} onChange={setApplication} /><section className="space-y-4"><h3 className="font-semibold">Application answers</h3>{application.questions.map((question, index) => <div key={question.id} className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"><p className="font-medium">{question.question}</p><p className="mt-3 text-xs uppercase tracking-wide text-slate-500">Generated answer</p><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{question.generated_answer}</p><textarea value={question.candidate_answer || question.generated_answer} onChange={(event) => { const questions = [...application.questions]; questions[index] = { ...question, candidate_answer: event.target.value }; setApplication({ ...application, questions }); }} rows={5} className="mt-3 w-full rounded-lg border border-slate-300 px-3 py-2 dark:border-slate-700 dark:bg-slate-950" /></div>)}</section><section className="rounded-xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900"><h3 className="font-semibold">Preparation notes</h3><ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-600 dark:text-slate-300">{(application.preparation_data.resume_suggestions || []).map((item) => <li key={item}>{item}</li>)}{(application.preparation_data.skills_to_highlight || []).map((item) => <li key={item}>Highlight: {item}</li>)}</ul></section><div className="flex flex-wrap gap-3"><button type="button" onClick={save} disabled={saving} className="rounded-lg border border-brand-600 px-4 py-2 text-sm font-medium text-brand-700 disabled:opacity-50">Save edits</button>{application.status === "ready_for_review" && <button type="button" onClick={approve} disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">Approve & continue</button>}{application.status === "approved" && <button type="button" onClick={openListing} disabled={saving} className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">Open listing for manual submission</button>}</div></div>;
}
