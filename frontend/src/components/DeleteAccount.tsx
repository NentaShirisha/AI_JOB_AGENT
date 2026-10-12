import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { ApiError } from "../services/api";

/** Permanently delete the account. The user types DELETE to confirm. */
export default function DeleteAccount() {
  const { deleteAccount } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleDelete(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await deleteAccount();
      navigate("/register", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "We couldn't delete your account. Please try again.");
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 card-pad">
      <h2 className="section-title">Delete account</h2>
      <p className="text-sm text-muted">
        Permanently removes your account, profile, resumes, matches, saved jobs and applications. This can't be undone.
      </p>
      {open ? (
        <form onSubmit={handleDelete} className="space-y-3">
          <label className="block text-sm">
            <span className="label">Type DELETE to confirm</span>
            <input
              className="input max-w-xs"
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              autoComplete="off"
              autoFocus
            />
          </label>
          {error && <p className="notice notice-error">{error}</p>}
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={confirm.trim() !== "DELETE" || busy}
              className="btn bg-danger text-white hover:bg-danger/90 disabled:opacity-50"
            >
              {busy ? "Deleting…" : "Delete my account"}
            </button>
            <button type="button" className="btn btn-ghost" onClick={() => { setOpen(false); setConfirm(""); setError(null); }}>
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <button type="button" className="btn border border-danger/40 text-danger hover:bg-danger-soft" onClick={() => setOpen(true)}>
          Delete account…
        </button>
      )}
    </section>
  );
}
