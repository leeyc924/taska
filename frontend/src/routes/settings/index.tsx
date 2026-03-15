import { createFileRoute } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, useEffect } from "react";
import { getSettings, updateSettings, testConnection } from "../../api/settings";
import type { AppSettings, ConnectionTestResult } from "../../api/settings";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";

export const Route = createFileRoute("/settings/")({
  component: SettingsPage,
});

interface FieldConfig {
  key: keyof AppSettings;
  label: string;
  type: "text" | "password";
  placeholder: string;
}

const FIELDS: FieldConfig[] = [
  {
    key: "default_model",
    label: "Default Model",
    type: "text",
    placeholder: "claude-sonnet-4-6",
  },
  {
    key: "artifact_base_path",
    label: "Artifact Base Path",
    type: "text",
    placeholder: "./artifacts",
  },
  {
    key: "langfuse_host",
    label: "Langfuse Host",
    type: "text",
    placeholder: "http://localhost:3000",
  },
  {
    key: "langfuse_public_key",
    label: "Langfuse Public Key",
    type: "password",
    placeholder: "pk-...",
  },
  {
    key: "langfuse_secret_key",
    label: "Langfuse Secret Key",
    type: "password",
    placeholder: "sk-...",
  },
];

function SettingsPage() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState<Partial<AppSettings>>({});
  const [saved, setSaved] = useState(false);
  const [connectionResult, setConnectionResult] = useState<ConnectionTestResult | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: getSettings,
  });

  useEffect(() => {
    if (data) {
      setForm(data);
    }
  }, [data]);

  const mutation = useMutation({
    mutationFn: updateSettings,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
  });

  const connectionMutation = useMutation({
    mutationFn: testConnection,
    onSuccess: (result) => setConnectionResult(result),
    onError: (err) => setConnectionResult({ success: false, error: err.message }),
  });

  function handleChange(key: keyof AppSettings, value: string) {
    setForm((prev) => ({ ...prev, [key]: value }));
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    mutation.mutate(form);
  }

  if (isLoading) {
    return (
      <div className="flex flex-col gap-6 max-w-2xl">
        <div>
          <h2 className="text-2xl font-bold text-text">Settings</h2>
          <p className="text-muted mt-1">Application configuration</p>
        </div>
        <p className="text-muted text-sm">Loading...</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <div>
        <h2 className="text-2xl font-bold text-text">Settings</h2>
        <p className="text-muted mt-1">Application configuration</p>
      </div>

      <Card>
        <form onSubmit={handleSubmit} className="flex flex-col gap-5">
          {FIELDS.map((field) => (
            <div key={field.key} className="flex flex-col gap-1.5">
              <label
                htmlFor={field.key}
                className="text-sm font-medium text-text"
              >
                {field.label}
              </label>
              <input
                id={field.key}
                type={field.type}
                className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
                placeholder={field.placeholder}
                value={(form[field.key] as string) ?? ""}
                onChange={(e) => handleChange(field.key, e.target.value)}
              />
            </div>
          ))}

          <div className="flex items-center gap-3 pt-2">
            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Saving..." : "Save Settings"}
            </Button>
            {saved && (
              <span className="text-sm text-green-600">Settings saved</span>
            )}
            {mutation.isError && (
              <span className="text-sm text-error">
                Failed to save: {mutation.error.message}
              </span>
            )}
          </div>
        </form>
      </Card>

      <Card>
        <div className="flex flex-col gap-4">
          <div>
            <h3 className="text-lg font-semibold text-text">API Connection</h3>
            <p className="text-muted text-sm mt-1">
              Test your Anthropic API connection (configured via .env)
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Button
              type="button"
              onClick={() => connectionMutation.mutate()}
              disabled={connectionMutation.isPending}
            >
              {connectionMutation.isPending ? "Testing..." : "Test Connection"}
            </Button>
            {connectionResult?.success && (
              <span className="text-sm text-green-600">
                Connected — {connectionResult.model} ({connectionResult.latency_ms}ms)
              </span>
            )}
            {connectionResult?.success === false && (
              <span className="text-sm text-error">
                Failed: {connectionResult.error}
              </span>
            )}
          </div>
        </div>
      </Card>
    </div>
  );
}
