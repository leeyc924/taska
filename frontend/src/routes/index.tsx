import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/")({
  component: DashboardPage,
});

function DashboardPage() {
  return (
    <div>
      <h2 className="text-2xl font-bold text-text">Dashboard</h2>
      <p className="text-muted mt-2">Coming soon...</p>
    </div>
  );
}
