import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, FolderOpen } from "lucide-react";
import { useState } from "react";
import { listProjects, createProject, deleteProject } from "../../api/projects";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";

export const Route = createFileRoute("/projects/")({
  component: ProjectsPage,
});

function ProjectsPage() {
  const [newName, setNewName] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [showForm, setShowForm] = useState(false);
  const queryClient = useQueryClient();

  const { data, isLoading } = useQuery({
    queryKey: ["projects"],
    queryFn: listProjects,
  });

  const createMutation = useMutation({
    mutationFn: createProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
      setNewName("");
      setNewDesc("");
      setShowForm(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });

  const projects = data?.items ?? [];

  function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim()) return;
    createMutation.mutate({ name: newName.trim(), description: newDesc.trim() || undefined });
  }

  return (
    <div className="flex flex-col gap-6 max-w-5xl">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-text">Projects</h2>
          <p className="text-muted mt-1">{data?.total ?? 0} projects total</p>
        </div>
        <Button onClick={() => setShowForm((v) => !v)}>
          <Plus size={16} /> New Project
        </Button>
      </div>

      {showForm && (
        <Card>
          <form onSubmit={handleCreate} className="flex flex-col gap-3">
            <h3 className="font-semibold text-text">Create Project</h3>
            <input
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="Project name"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              required
            />
            <input
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="Description (optional)"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
            />
            <div className="flex gap-2">
              <Button type="submit" disabled={createMutation.isPending}>
                {createMutation.isPending ? "Creating…" : "Create"}
              </Button>
              <Button type="button" variant="ghost" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {isLoading ? (
        <p className="text-muted text-sm">Loading…</p>
      ) : projects.length === 0 ? (
        <Card className="text-center py-12">
          <FolderOpen size={40} className="mx-auto text-muted mb-3" />
          <p className="text-muted">No projects yet. Create your first one!</p>
        </Card>
      ) : (
        <div className="grid grid-cols-3 gap-4">
          {projects.map((project) => (
            <Card key={project.id} className="flex flex-col gap-3">
              <div className="flex items-start justify-between">
                <Link
                  to="/projects/$projectId"
                  params={{ projectId: project.id }}
                  className="font-semibold text-text hover:text-primary transition-colors truncate"
                >
                  {project.name}
                </Link>
                {project.running_count > 0 && <Badge status="running" className="ml-2 shrink-0" />}
              </div>
              {project.description && (
                <p className="text-sm text-muted line-clamp-2">{project.description}</p>
              )}
              <div className="flex items-center justify-between mt-auto pt-2 border-t border-border">
                <span className="text-xs text-muted">{project.task_count} tasks</span>
                <button
                  onClick={() => deleteMutation.mutate(project.id)}
                  className="text-muted hover:text-error cursor-pointer transition-colors"
                  title="Delete project"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
