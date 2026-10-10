import { apiDownload, apiRequest } from "./api";

export interface ApplicationQuestion {
  id: number;
  question: string;
  generated_answer: string;
  candidate_answer: string;
  approved: boolean;
}

export interface TailoredCV {
  name: string;
  headline: string;
  contact: Partial<Record<"email" | "phone" | "location" | "linkedin" | "github" | "portfolio", string>>;
  summary: string;
  skills: string[];
  experience: { designation: string; company: string; start_date: string; end_date: string; bullets: string[] }[];
  projects: { name: string; description: string; technologies: string[] }[];
  education: { degree: string; institution: string; specialization: string; start_year: string; end_year: string }[];
  certifications: string[];
  achievements: string[];
}

export interface Application {
  id: number;
  job: number;
  job_title: string;
  company: string;
  resume: number | null;
  resume_version: number | null;
  status: string;
  cover_letter: string;
  preparation_data: {
    resume_suggestions?: string[];
    relevant_projects?: string[];
    skills_to_highlight?: string[];
    tailored_cv?: TailoredCV | null;
    cv_error?: string;
  };
  preparation_error: string;
  applied_at: string | null;
  notes: string;
  questions: ApplicationQuestion[];
  created_at: string;
  updated_at: string;
}

interface PaginatedApplications {
  results: Application[];
}

export async function listApplications(options: { search?: string; status?: string } = {}) {
  const params = new URLSearchParams();
  if (options.search) params.set("search", options.search);
  if (options.status) params.set("status", options.status);
  const query = params.toString() ? `?${params.toString()}` : "";
  const response = await apiRequest<Application[] | PaginatedApplications>(`/applications/${query}`);
  return Array.isArray(response) ? response : response.results;
}

export function prepareApplication(jobId: number, questions: string[]) {
  return apiRequest<Application>("/applications/prepare/", {
    method: "POST",
    body: JSON.stringify({ job_id: jobId, questions }),
  });
}

export function updateApplication(id: number, payload: Partial<Pick<Application, "cover_letter" | "notes" | "questions">> & { status?: string }) {
  return apiRequest<Application>(`/applications/${id}/`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function approveApplication(id: number) {
  return apiRequest<Application>(`/applications/${id}/approve/`, { method: "POST" });
}

export function assistApplication(id: number) {
  return apiRequest<{ opened: boolean; manual_submission_required: boolean; warning: string; url: string; title: string }>(
    `/applications/${id}/assist/`,
    { method: "POST" },
  );
}

export function regenerateCV(id: number) {
  return apiRequest<Application>(`/applications/${id}/cv/`, { method: "POST" });
}

export function saveCV(id: number, cv: TailoredCV) {
  return apiRequest<Application>(`/applications/${id}/cv/`, { method: "PUT", body: JSON.stringify({ tailored_cv: cv }) });
}

export function downloadCV(id: number, type: "pdf" | "docx") {
  return apiDownload(`/applications/${id}/cv/download/?type=${type}`, `CV.${type}`);
}
