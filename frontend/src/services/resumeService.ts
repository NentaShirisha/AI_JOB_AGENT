import { apiRequest } from "./api";
import type { JobMatch, JobSearchFilters, JobSource, PortalLink } from "./jobService";

export interface Resume {
  id: number;
  original_filename: string;
  version: number;
  extracted_text: string;
  parsed_data: Record<string, unknown> | null;
  text_extracted: boolean;
  extraction_warning: string;
  extraction_error: string;
  parse_status: "not_started" | "parsing" | "parsed" | "failed";
  parse_error: string;
  created_at: string;
  updated_at: string;
}

export async function listResumes() {
  const response = await apiRequest<Resume[] | { results: Resume[] }>("/resumes/");
  return Array.isArray(response) ? response : response.results;
}

export async function uploadResume(file: File) {
  const body = new FormData();
  body.append("file", file);
  return apiRequest<Resume>("/resumes/upload/", { method: "POST", body });
}

export async function parseResume(id: number) {
  return apiRequest<Resume>(`/resumes/${id}/parse/`, { method: "POST" });
}

export interface ResumeJobResults {
  resume_id: number;
  search_terms: string[];
  skills: string[];
  searched_count: number;
  providers: string[];
  warnings: string[];
  matches: JobMatch[];
  location: string;
  portal_links: PortalLink[];
  sources: JobSource[];
  filters?: Partial<JobSearchFilters>;
  searched_at?: string | null;
}

/** The resume's most recent job search, or null if it has never been searched. */
export async function getSavedJobsForResume(id: number) {
  return (await apiRequest<ResumeJobResults | null>(`/resumes/${id}/jobs/`)) ?? null;
}

export async function findJobsForResume(id: number, filters: JobSearchFilters) {
  return apiRequest<ResumeJobResults>(`/resumes/${id}/jobs/`, { method: "POST", body: JSON.stringify(filters) });
}
