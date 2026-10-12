import { apiRequest } from "./api";
import type { AuthTokens, User } from "../types/auth";

export interface RegisterPayload {
  username: string;
  email: string;
  password: string;
  password_confirm: string;
  first_name?: string;
  last_name?: string;
}

export interface Session extends AuthTokens {
  user: User;
}

export async function register(payload: RegisterPayload): Promise<Session> {
  return apiRequest<Session>("/auth/register/", {
    method: "POST",
    body: JSON.stringify(payload),
  }, false);
}

export async function login(username: string, password: string): Promise<Session> {
  return apiRequest<Session>("/auth/login/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  }, false);
}

/** Wake a sleeping server (free hosting) while the user is still typing. */
export function warmUp() {
  apiRequest("/health/", {}, false).catch(() => undefined);
}

export async function fetchMe(): Promise<User> {
  return apiRequest<User>("/auth/me/");
}

/** Permanently delete the signed-in account and all its data. */
export async function deleteAccount(): Promise<void> {
  await apiRequest<null>("/auth/me/", {
    method: "DELETE",
    body: JSON.stringify({ confirm: "DELETE" }),
  });
}

export function storeTokens(tokens: AuthTokens) {
  localStorage.setItem("access_token", tokens.access);
  localStorage.setItem("refresh_token", tokens.refresh);
}

export function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

export function hasStoredSession(): boolean {
  return Boolean(localStorage.getItem("access_token"));
}

/** Google's public OAuth client ID, or "" when Google sign-in isn't set up. */
export async function getGoogleClientId(): Promise<string> {
  const config = await apiRequest<{ client_id: string }>("/auth/google/", {}, false);
  return config.client_id || "";
}

/** Exchange the Google access token from our sign-in button for a JobWayFinder session (account created on first use). */
export async function googleSignIn(accessToken: string): Promise<Session & { created: boolean }> {
  return apiRequest<Session & { created: boolean }>("/auth/google/", {
    method: "POST",
    body: JSON.stringify({ access_token: accessToken }),
  }, false);
}
