import { apiRequest } from "./api";

export interface JobPreference {
  id: number;
  preferred_roles: string[];
  preferred_locations: string[];
  remote_preference: "any" | "remote" | "hybrid" | "onsite";
  minimum_salary: string | null;
  maximum_salary: string | null;
  minimum_experience: string | null;
  maximum_experience: string | null;
  preferred_skills: string[];
  excluded_companies: string[];
  created_at: string;
  updated_at: string;
}

export interface Job {
  id: number;
  title: string;
  company: string;
  description: string;
  location: string;
  salary_min: string | null;
  salary_max: string | null;
  experience_required: string;
  remote: boolean;
  url: string;
  source: string;
  posted_at: string | null;
  skills: string[];
  created_by: number | null;
  created_at: string;
}

export interface JobMatch {
  id: number;
  job: number;
  job_title: string;
  company: string;
  job_description: string;
  job_location: string;
  job_url: string;
  job_remote: boolean;
  job_skills: string[];
  job_provider: string;
  job_publisher: string;
  job_posted_at: string | null;
  job_salary_min: string | null;
  job_salary_max: string | null;
  skill_score: string;
  experience_score: string;
  location_score: string;
  salary_score: string;
  semantic_score: string;
  overall_score: string;
  explanation: string;
  matched_skills: string[];
  missing_skills: string[];
}

interface PaginatedJobs {
  results: Job[];
}

interface PaginatedMatches {
  results: JobMatch[];
}

export function getJobPreferences() {
  return apiRequest<JobPreference>("/jobs/preferences/");
}

export function updateJobPreferences(payload: Partial<JobPreference>) {
  return apiRequest<JobPreference>("/jobs/preferences/", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export async function listJobs(search = "") {
  const query = search ? `?search=${encodeURIComponent(search)}` : "";
  const response = await apiRequest<Job[] | PaginatedJobs>(`/jobs/${query}`);
  return Array.isArray(response) ? response : response.results;
}

export function createJob(payload: {
  title: string;
  company: string;
  description: string;
  location: string;
  url: string;
  remote: boolean;
  experience_required: string;
  skills: string[];
}) {
  return apiRequest<Job>("/jobs/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function discoverPublicJobs(source: "greenhouse" | "lever", identifier: string) {
  return apiRequest<{ found: number; imported: number; matching: "queued" | "unavailable" }>("/jobs/discover/", {
    method: "POST",
    body: JSON.stringify({ source, identifier }),
  });
}

export function matchJob(jobId: number) {
  return apiRequest<JobMatch>(`/matches/jobs/${jobId}/`, { method: "POST" });
}

export async function listSimilarJobs(jobId: number) {
  const response = await apiRequest<Job[] | PaginatedJobs>(`/jobs/${jobId}/similar/`);
  return Array.isArray(response) ? response : response.results;
}

export async function listRecommendations(options: { minScore: number; search: string; remoteOnly: boolean; postedWithin?: PostedWithin }) {
  const params = new URLSearchParams({ min_score: String(options.minScore), posted_within: options.postedWithin ?? "30" });
  if (options.search) params.set("search", options.search);
  if (options.remoteOnly) params.set("remote", "true");
  const response = await apiRequest<JobMatch[] | PaginatedMatches>(`/recommendations/?${params.toString()}`);
  return Array.isArray(response) ? response : response.results;
}

export type PostedWithin = "1" | "3" | "7" | "30" | "any";
export type JobSort = "relevance" | "date";

export interface JobSearchFilters {
  posted_within: PostedWithin;
  sort: JobSort;
}

export interface JobSource {
  name: string;
  covers: string;
  enabled: boolean;
  remote_only: boolean;
}

export interface PortalLink {
  name: string;
  url: string;
}

export interface JobSearchResults {
  query: string;
  location: string;
  searched_count: number;
  warnings: string[];
  matches: JobMatch[];
  providers: string[];
  portal_links: PortalLink[];
  sources: JobSource[];
}

export function getJobSearchDefaults() {
  return apiRequest<{ sources: JobSource[]; default_query: string; default_location: string }>("/jobs/search/");
}

export function searchJobs(payload: { query: string; location: string; remote_only: boolean } & JobSearchFilters) {
  return apiRequest<JobSearchResults>("/jobs/search/", { method: "POST", body: JSON.stringify(payload) });
}

export async function listSavedJobs(search = "") {
  const query = search ? `?search=${encodeURIComponent(search)}` : "";
  const response = await apiRequest<Job[] | PaginatedJobs>(`/jobs/saved/${query}`);
  return Array.isArray(response) ? response : response.results;
}

export function listSavedJobIds() {
  return apiRequest<number[]>("/jobs/saved/ids/");
}

export function saveJob(jobId: number) {
  return apiRequest<{ saved: boolean }>(`/jobs/${jobId}/save/`, { method: "POST" });
}

export function unsaveJob(jobId: number) {
  return apiRequest<null>(`/jobs/${jobId}/save/`, { method: "DELETE" });
}

export interface LearningResource {
  name: string;
  url: string;
  free: boolean;
}

export interface ImproveInfo {
  match_id: number;
  current_score: string;
  potential_score: string;
  missing: { skill: string; gain: string; resources: LearningResource[] }[];
  factors: { key: string; label: string; score: string; weight: number; points_lost: string; tip: string }[];
}

/** Missing skills for a job, how much each would raise the fit, and where to learn them. */
export function getImproveInfo(matchId: number) {
  return apiRequest<ImproveInfo>(`/matches/${matchId}/improve/`);
}

/** Add a skill the user has learned to their profile; returns the re-scored match. */
export function markSkillLearned(matchId: number, skill: string) {
  return apiRequest<{ match: JobMatch; improve: ImproveInfo }>(`/matches/${matchId}/learned/`, {
    method: "POST",
    body: JSON.stringify({ skill }),
  });
}
