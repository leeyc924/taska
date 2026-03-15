import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, ArrowLeft, RefreshCw } from "lucide-react";
import { useState } from "react";
import { getProject } from "../../api/projects";
import { listTasks, createTask } from "../../api/tasks";
import { KanbanBoard } from "../../components/kanban/KanbanBoard";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export const Route = createFileRoute("/projects/$projectId")({
  component: ProjectKanbanPage,
});

function ProjectKanbanPage() {
  const { projectId } = Route.useParams();
  const [newTitle, setNewTitle] = useState("");
  const [showForm, setShowForm] = useState(false);
  const queryClient = useQueryClient();

  const { data: project } = useQuery({
    queryKey: ["project", projectId],
    queryFn: () => getProject(projectId),
  });

  const { data: tasksData, isLoading } = useQuery({
    queryKey: ["tasks", projectId],
    queryFn: () => listTasks(projectId, { limit: 100 }),
  });

  const createMutation = useMutation({
    mutationFn: (title: string) => createTask(projectId, { title }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
      setNewTitle("");
      setShowForm(false);
    },
  });

  const tasks = tasksData?.items ?? [];

  function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!newTitle.trim()) return;
    createMutation.mutate(newTitle.trim());
  }

  return (
    <div className="flex flex-col gap-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Link to="/projects" className="text-muted hover:text-text transition-colors">
          <ArrowLeft size={20} />
        </Link>
        <div className="flex-1 min-w-0">
          <h2 className="text-2xl font-bold text-text truncate">
            {project?.name ?? "Loading…"}
          </h2>
          {project?.description && (
            <p className="text-muted mt-0.5 text-sm">{project.description}</p>
          )}
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              queryClient.invalidateQueries({ queryKey: ["tasks", projectId] });
            }}
          >
            <RefreshCw size={14} /> Refresh
          </Button>
          <Button size="sm" onClick={() => setShowForm((v) => !v)}>
            <Plus size={14} /> New Task
          </Button>
        </div>
      </div>

      {/* New Task Form */}
      {showForm && (
        <Card className="max-w-md">
          <form onSubmit={handleCreate} className="flex flex-col gap-3">
            <h3 className="font-semibold text-text">New Task</h3>
            <input
              className="border border-border rounded-lg px-3 py-2 text-sm text-text bg-background focus:outline-none focus:ring-2 focus:ring-primary"
              placeholder="Task title"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              autoFocus
              required
            />
            <div className="flex gap-2">
              <Button type="submit" size="sm" disabled={createMutation.isPending}>
                {createMutation.isPending ? "Adding…" : "Add Task"}
              </Button>
              <Button type="button" variant="ghost" size="sm" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* Kanban Board */}
      {isLoading ? (
        <p className="text-muted text-sm">Loading tasks…</p>
      ) : (
        <KanbanBoard tasks={tasks} projectId={projectId} />
      )}
    </div>
  );
}
