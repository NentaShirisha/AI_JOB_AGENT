// Locally Vite proxies /api to Django; in production VITE_API_BASE_URL points at the deployed API.
const API_BASE = `${(import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "")}/api`;

export class ApiError extends Error {
  status: number;
  details: unknown;

  constructor(message: string, status: number, details?: unknown) {
    super(message);
    this.status = status;
    this.details = details;
  }
}

function getAccessToken(): string | null {
  return localStorage.getItem("access_token");
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  auth = true,
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (auth) {
    const token = getAccessToken();
    if (token) {
      headers.set("Authorization", `Bearer ${token}`);
    }
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    if (data && typeof data === "object") {
      const record = data as Record<string, unknown>;
      if (typeof record.detail === "string") message = record.detail;
      else if (typeof record.message === "string") message = record.message;
      else {
        const validationMessages = Object.entries(record)
          .flatMap(([field, value]) => {
            const messages = Array.isArray(value) ? value : [value];
            return messages.filter((item): item is string => typeof item === "string").map((item) => `${field}: ${item}`);
          });
        if (validationMessages.length) message = validationMessages.join(" ");
      }
    }
    throw new ApiError(message, response.status, data);
  }

  return data as T;
}
