import { createRootRoute, Outlet, Link } from "@tanstack/react-router";
import { LayoutDashboard, FolderKanban, Bot, BookOpen, Play, Settings } from "lucide-react";

export const Route = createRootRoute({
  component: RootLayout,
});

function RootLayout() {
  return (
    <div className="flex h-screen bg-background font-sans">
      <aside className="w-[200px] bg-surface border-r border-border flex flex-col p-5 shrink-0">
        <h1 className="text-lg font-bold text-primary mb-5 px-2">taska</h1>
        <nav className="flex flex-col gap-0.5">
          <NavLink to="/" icon={<LayoutDashboard size={18} />} label="Dashboard" />
          <NavLink to="/projects" icon={<FolderKanban size={18} />} label="Projects" />
          <NavLink to="/agents" icon={<Bot size={18} />} label="Agents" />
          <NavLink to="/context-library" icon={<BookOpen size={18} />} label="Library" />
          <NavLink to="/runs" icon={<Play size={18} />} label="Runs" />
        </nav>
        <div className="mt-auto">
          <NavLink to="/settings" icon={<Settings size={18} />} label="Settings" />
        </div>
      </aside>
      <main className="flex-1 overflow-auto p-6 bg-background">
        <Outlet />
      </main>
    </div>
  );
}

function NavLink({ to, icon, label }: { to: string; icon: React.ReactNode; label: string }) {
  return (
    <Link
      to={to}
      className="flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm text-muted hover:bg-background hover:text-text transition-colors cursor-pointer"
      activeProps={{ className: "!bg-[#EEF2FF] !text-primary !font-semibold" }}
    >
      {icon}
      {label}
    </Link>
  );
}
