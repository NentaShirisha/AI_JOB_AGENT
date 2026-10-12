import { useEffect, type ReactNode } from "react";
import { warmUp } from "../services/authService";

const steps = [
  ["Upload your resume", "It is read once and turned into a profile you can edit."],
  ["Search live openings", "LinkedIn, Indeed, Naukri and more, ranked by how well they fit you."],
  ["Apply with a tailored CV", "A cover letter and CV for each job, using only facts from your resume."],
];

export default function AuthShell({ title, subtitle, children, footer }: {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  useEffect(() => {
    warmUp(); // start waking the server while the form is being filled in
  }, []);

  return (
    <div className="grid min-h-screen lg:grid-cols-[1fr_1.1fr]">
      <div className="flex flex-col px-6 py-8 sm:px-12">
        <p className="font-serif text-xl font-semibold tracking-tight">JobWayFinder</p>
        <div className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center py-12">
          <h1 className="page-title">{title}</h1>
          <p className="mt-2 text-sm text-muted">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <p className="mt-8 text-sm text-muted">{footer}</p>
        </div>
      </div>
      <aside className="hidden border-l border-line bg-surface lg:flex lg:items-center">
        <div className="mx-auto max-w-md px-12">
          <p className="font-serif text-2xl font-semibold leading-snug">
            Find jobs that fit.
            <br />
            Apply with a tailored CV.
          </p>
          <ol className="mt-10 space-y-7">
            {steps.map(([heading, body], index) => (
              <li key={heading} className="flex gap-4">
                <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-line-strong text-xs tabular-nums text-muted">
                  {index + 1}
                </span>
                <div>
                  <p className="text-sm font-medium">{heading}</p>
                  <p className="mt-0.5 text-sm text-muted">{body}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </aside>
    </div>
  );
}
