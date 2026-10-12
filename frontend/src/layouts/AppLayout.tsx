import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";
import { useTheme } from "../hooks/useTheme";

const navGroups = [
  {
    label: "Find work",
    items: [
      { to: "/dashboard", label: "Overview" },
      { to: "/find-jobs", label: "Find jobs" },
      { to: "/resume", label: "Resume" },
    ],
  },
  {
    label: "Track",
    items: [
      { to: "/recommendations", label: "Recommended" },
      { to: "/jobs", label: "Saved jobs" },
      { to: "/applications", label: "Applications" },
      { to: "/analytics", label: "Analytics" },
    ],
  },
  {
    label: "Account",
    items: [
      { to: "/profile", label: "Profile" },
      { to: "/preferences", label: "Preferences" },
    ],
  },
];

const linkClass = ({ isActive }: { isActive: boolean }) =>
  [
    "block rounded px-2.5 py-1.5 text-sm transition-colors",
    isActive ? "bg-subtle font-medium text-ink" : "text-muted hover:bg-subtle hover:text-ink",
  ].join(" ");

export default function AppLayout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const name = [user?.first_name, user?.last_name].filter(Boolean).join(" ") || user?.username;

  return (
    <div className="min-h-screen lg:flex">
      <aside className="border-b border-line bg-surface lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-60 lg:shrink-0 lg:flex-col lg:border-b-0 lg:border-r">
        <div className="flex items-center justify-between px-5 py-4 lg:block lg:py-6">
          <p className="font-serif text-xl font-semibold tracking-tight">JobWayFinder</p>
          <p className="hidden text-xs text-muted lg:mt-0.5 lg:block">Find jobs that fit, apply with a tailored CV</p>
          <button type="button" onClick={logout} className="btn btn-ghost btn-sm lg:hidden">
            Sign out
          </button>
        </div>

        <nav className="flex gap-1 overflow-x-auto px-3 pb-3 lg:flex-1 lg:flex-col lg:gap-6 lg:overflow-visible lg:pb-0">
          {navGroups.map((group) => (
            <div key={group.label} className="flex gap-1 lg:block lg:space-y-0.5">
              <p className="hidden px-2.5 pb-1 text-xs font-medium text-faint lg:block">{group.label}</p>
              {group.items.map((item) => (
                <NavLink key={item.to} to={item.to} className={linkClass}>
                  <span className="whitespace-nowrap">{item.label}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="hidden border-t border-line px-5 py-4 lg:block">
          <p className="truncate text-sm font-medium">{name}</p>
          <p className="truncate text-xs text-muted">{user?.email}</p>
          <div className="mt-3 flex gap-1">
            <button type="button" onClick={toggleTheme} className="btn btn-ghost btn-sm -ml-2">
              {theme === "dark" ? "Light theme" : "Dark theme"}
            </button>
            <button type="button" onClick={logout} className="btn btn-ghost btn-sm">
              Sign out
            </button>
          </div>
        </div>
      </aside>

      <main className="min-w-0 flex-1 overflow-x-hidden px-4 py-8 sm:px-8 lg:px-12 lg:py-10">
        <Outlet />
      </main>
    </div>
  );
}
