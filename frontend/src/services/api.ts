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

const FRIENDLY_ERROR = "Something went wrong on our side. Please refresh the page or try again in a moment.";

function getAccessToken(): string | null {
  return localStorage.getItem("access_token");
}

let refreshing: Promise<boolean> | null = null;

/** Swap the refresh token for a new access token; shared so parallel requests refresh once. */
function refreshSession(): Promise<boolean> {
  const refresh = localStorage.getItem("refresh_token");
  if (!refresh) return Promise.resolve(false);
  refreshing ??= fetch(`${API_BASE}/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  })
    .then(async (response) => {
      if (!response.ok) return false;
      const tokens = (await response.json()) as { access: string; refresh?: string };
      localStorage.setItem("access_token", tokens.access);
      if (tokens.refresh) localStorage.setItem("refresh_token", tokens.refresh);
      return true;
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  auth = true,
  retried = false,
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

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });
  } catch {
    // Offline, or the server is still starting up.
    throw new ApiError("We couldn't reach the server. Check your connection and try again in a moment.", 0);
  }

  // Expired sign-in: renew it quietly and repeat the request once.
  if (response.status === 401 && auth && !retried && (await refreshSession())) {
    return apiRequest<T>(path, options, auth, true);
  }

  const text = await response.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      // Not JSON (e.g. an HTML error page while the server is updating): never show it raw.
      data = { detail: FRIENDLY_ERROR };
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

/** Download a file from an authenticated endpoint and save it with the server's filename. */
export async function apiDownload(path: string, fallbackName: string): Promise<void> {
  const headers = new Headers();
  const send = () => {
    const token = getAccessToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    return fetch(`${API_BASE}${path}`, { headers });
  };
  let response = await send();
  if (response.status === 401 && (await refreshSession())) response = await send();
  if (!response.ok) {
    let message = `Download failed (${response.status})`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") message = data.detail;
    } catch {
      // keep the generic message
    }
    throw new ApiError(message, response.status);
  }
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const filename = /filename="([^"]+)"/.exec(disposition)?.[1] ?? fallbackName;
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
