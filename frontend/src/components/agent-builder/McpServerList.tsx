import { useState } from "react";
import { Plus, Trash2, Server } from "lucide-react";
import { Button } from "../ui/Button";

interface McpServer {
  name: string;
  url: string;
  status?: "connected" | "disconnected" | "unknown";
}

interface McpServerListProps {
  servers: McpServer[];
  onChange: (servers: McpServer[]) => void;
}

export function McpServerList({ servers, onChange }: McpServerListProps) {
  const [newName, setNewName] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [showForm, setShowForm] = useState(false);

  function addServer() {
    if (!newName.trim() || !newUrl.trim()) return;
    const server: McpServer = {
      name: newName.trim(),
      url: newUrl.trim(),
      status: "unknown",
    };
    onChange([...servers, server]);
    setNewName("");
    setNewUrl("");
    setShowForm(false);
  }

  function removeServer(index: number) {
    onChange(servers.filter((_, i) => i !== index));
  }

  const statusColor: Record<string, string> = {
    connected: "bg-success",
    disconnected: "bg-error",
    unknown: "bg-muted",
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <label className="text-sm font-medium text-text">MCP Servers</label>
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => setShowForm((v) => !v)}
        >
          <Plus size={14} /> Add
        </Button>
      </div>

      {showForm && (
        <div className="border border-border rounded-lg p-3 bg-background flex flex-col gap-2">
          <input
            className="border border-border rounded-lg px-3 py-1.5 text-sm text-text bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
            placeholder="Server name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
          />
          <input
            className="border border-border rounded-lg px-3 py-1.5 text-sm text-text bg-surface focus:outline-none focus:ring-2 focus:ring-primary"
            placeholder="URL (e.g. http://localhost:3000)"
            value={newUrl}
            onChange={(e) => setNewUrl(e.target.value)}
          />
          <div className="flex gap-2">
            <Button type="button" size="sm" onClick={addServer}>
              Add
            </Button>
            <Button type="button" variant="ghost" size="sm" onClick={() => setShowForm(false)}>
              Cancel
            </Button>
          </div>
        </div>
      )}

      {servers.length === 0 ? (
        <p className="text-xs text-muted py-2">No MCP servers configured.</p>
      ) : (
        <div className="flex flex-col gap-1.5">
          {servers.map((server, idx) => (
            <div
              key={idx}
              className="flex items-center gap-2 border border-border rounded-lg px-3 py-2 bg-surface"
            >
              <Server size={14} className="text-muted shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-text truncate">{server.name}</p>
                <p className="text-xs text-muted truncate">{server.url}</p>
              </div>
              <span
                className={`w-2 h-2 rounded-full shrink-0 ${statusColor[server.status ?? "unknown"]}`}
                title={server.status ?? "unknown"}
              />
              <button
                type="button"
                onClick={() => removeServer(idx)}
                className="text-muted hover:text-error cursor-pointer transition-colors"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
