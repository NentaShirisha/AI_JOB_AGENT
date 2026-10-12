import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../services/api";
import { getGoogleClientId } from "../services/authService";

// Minimal typing for Google Identity Services (https://accounts.google.com/gsi/client).
interface GoogleIdentity {
  accounts: {
    id: {
      initialize(options: { client_id: string; callback: (response: { credential: string }) => void; ux_mode?: string }): void;
      renderButton(element: HTMLElement, options: Record<string, string | number>): void;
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

/** Google's official "Continue with Google" button; renders nothing until Google sign-in is configured. */
export default function GoogleButton({ text = "continue_with" }: { text?: "continue_with" | "signup_with" | "signin_with" }) {
  const { loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const holder = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getGoogleClientId()
      .then(async (clientId) => {
        if (!clientId || cancelled) return;
        await loadGoogleScript();
        if (cancelled || !window.google || !holder.current) return;
        window.google.accounts.id.initialize({
          client_id: clientId,
          callback: async ({ credential }) => {
            setBusy(true);
            setError(null);
            try {
              await loginWithGoogle(credential);
              navigate("/dashboard");
            } catch (err) {
              setError(err instanceof ApiError ? err.message : "We couldn't sign you in with Google. Please try again.");
            } finally {
              setBusy(false);
            }
          },
        });
        window.google.accounts.id.renderButton(holder.current, {
          theme: "outline",
          size: "large",
          shape: "rectangular",
          text,
          logo_alignment: "center",
          width: Math.min(384, window.innerWidth - 48), // Google caps the width at 400px
        });
        setReady(true);
      })
      .catch(() => undefined); // no Google button if it can't load; email sign-in still works
    return () => {
      cancelled = true;
    };
  }, [loginWithGoogle, navigate, text]);

  return (
    <div className={ready ? "space-y-3" : "hidden"}>
      <div ref={holder} className={`flex min-h-[44px] justify-center ${busy ? "pointer-events-none opacity-60" : ""}`} />
      {busy && <p className="text-center text-sm text-muted">Signing you in…</p>}
      {error && <p className="notice notice-error">{error}</p>}
      <div className="flex items-center gap-3 text-xs text-faint">
        <span className="h-px flex-1 bg-line" />
        or with email
        <span className="h-px flex-1 bg-line" />
      </div>
    </div>
  );
}
