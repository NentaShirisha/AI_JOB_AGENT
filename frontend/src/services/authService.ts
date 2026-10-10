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

export async function register(payload: RegisterPayload): Promise<User> {
  return apiRequest<User>("/auth/register/", {
    method: "POST",
    body: JSON.stringify(payload),
  }, false);
}

export async function login(username: string, password: string): Promise<AuthTokens> {
  return apiRequest<AuthTokens>("/auth/login/", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  }, false);
}

export async function fetchMe(): Promise<User> {
  return apiRequest<User>("/auth/me/");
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
