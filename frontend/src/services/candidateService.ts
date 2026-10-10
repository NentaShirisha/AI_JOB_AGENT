import { apiRequest } from "./api";
import type { Candidate } from "../types/candidate";

function normalizeUrl(value: string | null | undefined) {
  const trimmed = value?.trim() ?? "";
  if (!trimmed) return "";
  return /^https?:\/\//i.test(trimmed) ? trimmed : `https://${trimmed}`;
}

export async function getCandidate(): Promise<Candidate> {
  return apiRequest<Candidate>("/candidate/");
}

export async function updateCandidate(payload: Partial<Candidate>): Promise<Candidate> {
  const normalized = {
    ...payload,
    linkedin_url: normalizeUrl(payload.linkedin_url),
    github_url: normalizeUrl(payload.github_url),
    portfolio_url: normalizeUrl(payload.portfolio_url),
    years_of_experience:
      payload.years_of_experience === "" ? null : payload.years_of_experience,
    experiences: payload.experiences?.map((experience) => ({
      ...experience,
      start_date: experience.start_date || null,
      end_date: experience.end_date || null,
    })),
    education: payload.education?.map((education) => ({
      ...education,
      start_year: education.start_year ?? null,
      end_year: education.end_year ?? null,
    })),
  };
  return apiRequest<Candidate>("/candidate/", {
    method: "PUT",
    body: JSON.stringify(normalized),
  });
}
