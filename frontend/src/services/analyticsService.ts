import { apiRequest } from "./api";

export interface Analytics {
  jobs_discovered: number;
  jobs_matched: number;
  high_matches: number;
  applications_prepared: number;
  applications_submitted: number;
  interviews: number;
  rejections: number;
  offers: number;
  response_rate: number;
  interview_rate: number;
  status_breakdown: Record<string, number>;
}

export function getAnalytics() {
  return apiRequest<Analytics>("/analytics/");
}
