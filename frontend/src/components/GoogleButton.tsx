import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../services/api";
import { getGoogleClientId } from "../services/authService";

// Minimal typing for Google Identity Services' OAuth token client (https://accounts.google.com/gsi/client).
interface TokenResponse {
  access_token?: string;
  error?: string;
}

interface TokenClient {
  requestAccessToken(options?: { prompt?: string }): void;
}

interface GoogleIdentity {
  accounts: {
    oauth2: {
      initTokenClient(options: {
        client_id: string;
        scope: string;
        callback: (response: TokenResponse) => void;
        error_callback?: (error: { type: string }) => void;
      }): TokenClient;
    };
  };
}

declare global {
  interface Window {
    google?: GoogleIdentity;
  }
}

let scriptLoading: Promise<void> | null = null;

function loadGoogleScript() {
  scriptLoading ??= new Promise<void>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => {
      scriptLoading = null;
      reject(new Error("Google script failed to load"));
    };
    document.head.appendChild(script);
  });
  return scriptLoading;
}

const labels = {
  signin_with: "Sign in with Google",
  signup_with: "Sign up with Google",
  continue_with: "Continue with Google",
};

function GoogleLogo() {
  return (
    <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
      <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
      <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
      <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
      <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
    </svg>
  );
}

/** A plain "Sign in with Google" button (no account details shown on the page); hidden until Google sign-in is set up. */
export default function GoogleButton({ text = "continue_with" }: { text?: keyof typeof labels }) {
  const { loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const client = useRef<TokenClient | null>(null);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getGoogleClientId()
      .then(async (clientId) => {
        if (!clientId || cancelled) return;
        await loadGoogleScript();
        if (cancelled || !window.google) return;
        client.current = window.google.accounts.oauth2.initTokenClient({
          client_id: clientId,
          scope: "openid email profile",
          callback: async (response) => {
            if (!response.access_token) {
              setBusy(false);
              return; // the user closed or cancelled Google's window
            }
            try {
              await loginWithGoogle(response.access_token);
              navigate("/dashboard");
            } catch (err) {
              setError(err instanceof ApiError ? err.message : "We couldn't sign you in with Google. Please try again.");
            } finally {
              setBusy(false);
            }
          },
          error_callback: () => setBusy(false), // popup closed or blocked
        });
        setReady(true);
      })
      .catch(() => undefined); // no Google button if it can't load; email sign-in still works
    return () => {
      cancelled = true;
    };
  }, [loginWithGoogle, navigate]);

  function start() {
    setError(null);
    setBusy(true);
    client.current?.requestAccessToken({ prompt: "select_account" });
  }

  if (!ready) return null;

  return (
    <div className="space-y-3">
      <button
        type="button"
        onClick={start}
        disabled={busy}
        className="flex h-10 w-full items-center justify-center gap-3 rounded border border-[#dadce0] bg-white text-sm font-medium text-[#3c4043] transition-colors hover:bg-[#f8f9fa] disabled:opacity-60"
      >
        <GoogleLogo />
        {busy ? "Signing you in…" : labels[text]}
      </button>
      {error && <p className="notice notice-error">{error}</p>}
      <div className="flex items-center gap-3 text-xs text-faint">
        <span className="h-px flex-1 bg-line" />
        or with email
        <span className="h-px flex-1 bg-line" />
      </div>
    </div>
  );
}
