import { FormEvent, useState } from "react";
import { Link, Navigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import GoogleButton from "../components/GoogleButton";
import { useSlowNotice } from "../hooks/useSlowNotice";
import { ApiError } from "../services/api";
import { useAuth } from "../hooks/useAuth";

const fields = [
  { key: "first_name", label: "First name", type: "text", required: false, wide: false, autoComplete: "given-name" },
  { key: "last_name", label: "Last name", type: "text", required: false, wide: false, autoComplete: "family-name" },
  { key: "username", label: "Username", type: "text", required: true, wide: true, autoComplete: "username" },
  { key: "email", label: "Email", type: "email", required: true, wide: true, autoComplete: "email" },
  { key: "password", label: "Password", type: "password", required: true, wide: false, autoComplete: "new-password" },
  { key: "password_confirm", label: "Confirm password", type: "password", required: true, wide: false, autoComplete: "new-password" },
] as const;

export default function Register() {
  const { register, user } = useAuth();
  const [form, setForm] = useState({
    username: "",
    email: "",
    password: "",
    password_confirm: "",
    first_name: "",
    last_name: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const slow = useSlowNotice(submitting);

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  function updateField(key: keyof typeof form, value: string) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await register(form);
    } catch (err) {
      if (err instanceof ApiError && err.details && typeof err.details === "object") {
        const details = err.details as Record<string, string[] | string>;
        const first = Object.values(details)[0];
        setError(Array.isArray(first) ? first[0] : String(first));
      } else {
        setError(err instanceof ApiError ? err.message : "Registration failed.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AuthShell
      title="Create your account"
      subtitle="It takes a minute. Your resume comes next."
      footer={<>Already have an account? <Link to="/login" className="link">Sign in</Link></>}
    >
      <div className="mb-6">
        <GoogleButton text="signup_with" />
      </div>
      <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
        {fields.map((field) => (
          <label key={field.key} className={`block ${field.wide ? "sm:col-span-2" : ""}`}>
            <span className="label">{field.label}</span>
            <input
              type={field.type}
              className="input"
              value={form[field.key]}
              onChange={(e) => updateField(field.key, e.target.value)}
              required={field.required}
              autoComplete={field.autoComplete}
            />
          </label>
        ))}
        {error && <p className="notice notice-error sm:col-span-2">{error}</p>}
        {slow && <p className="text-sm text-muted sm:col-span-2">Getting things ready… this can take up to a minute the first time.</p>}
        <button type="submit" disabled={submitting} className="btn btn-primary sm:col-span-2">
          {submitting ? "Creating account…" : "Create account"}
        </button>
      </form>
    </AuthShell>
  );
}
