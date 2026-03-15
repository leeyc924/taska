import { createFileRoute } from "@tanstack/react-router";
import { Card } from "../../components/ui/Card";

export const Route = createFileRoute("/settings/")({
  component: SettingsPage,
});

function SettingsPage() {
  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-bold text-text">Settings</h2>
        <p className="text-muted mt-1">Application configuration</p>
      </div>
      <Card>
        <p className="text-muted text-sm">Settings coming soon.</p>
      </Card>
    </div>
  );
}
