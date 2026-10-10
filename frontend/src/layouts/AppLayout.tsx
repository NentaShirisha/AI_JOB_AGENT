import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../hooks/useTheme";

const navItems = [
  { to: "/dashboard", label: "Dashboard" },
  { to: "/find-jobs", label: "Find jobs" },
  { to: "/profile", label: "Profile" },
  { to: "/resume", label: "Resume" },
  { to: "/preferences", label: "Preferences" },
  { to: "/jobs", label: "Saved jobs" },
  { to: "/recommendations", label: "Recommended" },
  { to: "/applications", label: "Applications" },
  { to: "/analytics", label: "Analytics" },
  { to: "/settings", label: "Settings", disabled: true },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen lg:flex">
      <aside className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:w-64 lg:border-b-0 lg:border-r">
        <div className="border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">
            Job Agent
          </p>
          <h1 className="text-lg font-semibold">AI Application Assistant</h1>
          <p className="mt-1 truncate text-sm text-slate-500">{user?.email}</p>
        </div>
        <nav className="flex gap-1 overflow-x-auto p-3 lg:flex-col">
          {navItems.map((item) =>
            item.disabled ? (
              <span
                key={item.to}
                className="cursor-not-allowed rounded-lg px-3 py-2 text-sm text-slate-400"
                title="Coming in a later phase"
              >
                {item.label}
              </span>
            ) : (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  [
                    "rounded-lg px-3 py-2 text-sm font-medium transition",
                    isActive
                      ? "bg-brand-50 text-brand-700 dark:bg-brand-700/20 dark:text-brand-100"
                      : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800",
                  ].join(" ")
                }
              >
                {item.label}
              </NavLink>
            ),
          )}
        </nav>
      </aside>

      <div className="flex min-h-screen flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-sm text-slate-500">
            AI job agent · Live jobs from LinkedIn, Indeed, Naukri & more
          </p>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-lg border border-slate-200 px-3 py-1.5 text-sm dark:border-slate-700"
            >
              {theme === "dark" ? "Light mode" : "Dark mode"}
            </button>
            <button
              type="button"
              onClick={logout}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm text-white dark:bg-slate-100 dark:text-slate-900"
            >
              Log out
            </button>
          </div>
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
