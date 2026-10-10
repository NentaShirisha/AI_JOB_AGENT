import { apiRequest } from "./api";

export interface ApplicationQuestion {
  id: number;
  question: string;
  generated_answer: string;
  candidate_answer: string;
  approved: boolean;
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
