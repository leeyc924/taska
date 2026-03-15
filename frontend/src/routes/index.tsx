import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { FolderOpen, CheckSquare, Play, Zap, ArrowRight } from "lucide-react";
import { listProjects } from "../api/projects";
import { listRuns } from "../api/workflows";
import { getTokensToday } from "../api/stats";
import { Card } from "../components/ui/Card";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import type { Project, WorkflowRun } from "../types";

export const Route = createFileRoute("/")({
  component: DashboardPage,
});

function StatCard({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string | number;
}) {
  return (
    <Card className="flex items-start gap-4">
      <div className="p-2.5 rounded-lg bg-[#EEF2FF] text-primary shrink-0">{icon}</div>
      <div>
        <p className="text-sm text-muted">{label}</p>
        <p className="text-2xl font-bold text-text mt-0.5">{value}</p>
      </div>
    </Card>
  );
}

function ProjectCard({ project }: { project: Project }) {
  return (
    <Link to="/projects/$projectId" params={{ projectId: project.id }}>
      <Card className="flex flex-col gap-3 h-full">
        <div className="flex items-start justify-between">
          <h3 className="font-semibold text-text truncate">{project.name}</h3>
          {project.running_count > 0 && (
            <Badge status="running" className="ml-2 shrink-0" />
          )}
        </div>
        {project.description && (
          <p className="text-sm text-muted line-clamp-2">{project.description}</p>
        )}
        <div className="flex items-center gap-4 mt-auto pt-2 border-t border-border text-xs text-muted">
          <span>{project.task_count} tasks</span>
          {project.running_count > 0 && (
            <span className="text-blue-600">{project.running_count} running</span>
          )}
        </div>
      </Card>
    </Link>
  );
}

function RunRow({ run }: { run: WorkflowRun }) {
  const duration =
    run.started_at && run.finished_at
      ? Math.round(
          (new Date(run.finished_at).getTime() - new Date(run.started_at).getTime()) / 1000
        )
      : null;

  return (
    <div className="flex items-center justify-between py-3 border-b border-border last:border-0">
      <div className="flex items-center gap-3">
        <Badge status={run.status} />
        <span className="text-sm text-text font-medium">Run #{run.run_number}</span>
        <span className="text-xs text-muted">{run.workflow_id.slice(0, 8)}…</span>
      </div>
      <div className="flex items-center gap-4 text-xs text-muted">
        {duration !== null && <span>{duration}s</span>}
        <span>{new Date(run.created_at).toLocaleTimeString()}</span>
      </div>
    </div>
  );
}

function DashboardPage() {
  const { data: projectsData } = useQuery({
    queryKey: ["projects"],
    queryFn: () => listProjects(),
  });

  const { data: runsData } = useQuery({
    queryKey: ["runs"],
    queryFn: () => listRuns({ limit: 10 }),
  });

  const { data: statsData } = useQuery({
    queryKey: ["stats", "tokens-today"],
    queryFn: getTokensToday,
  });

  const projects = projectsData?.items ?? [];
  const runs = runsData?.items ?? [];

  const totalProjects = projectsData?.total ?? 0;
  const activeTasks = projects.reduce((sum, p) => sum + p.task_count, 0);
  const runningNow = projects.reduce((sum, p) => sum + p.running_count, 0);
  const tokensToday = statsData
    ? (statsData.total_input_tokens + statsData.total_output_tokens).toLocaleString()
    : "--";
  const recentRuns = runs.slice(0, 8);

  return (
    <div className="flex flex-col gap-8 max-w-6xl">
      <div>
        <h2 className="text-2xl font-bold text-text">Dashboard</h2>
        <p className="text-muted mt-1">Overview of your projects and workflow runs</p>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard
          icon={<FolderOpen size={20} />}
          label="Total Projects"
          value={totalProjects}
        />
        <StatCard
          icon={<CheckSquare size={20} />}
          label="Active Tasks"
          value={activeTasks}
        />
        <StatCard
          icon={<Play size={20} />}
          label="Running Now"
          value={runningNow}
        />
        <StatCard
          icon={<Zap size={20} />}
          label="Tokens Today"
          value={tokensToday}
        />
      </div>

      {/* Projects Grid */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-text">Projects</h3>
          <Link to="/projects">
            <Button variant="ghost" size="sm">
              View all <ArrowRight size={14} />
            </Button>
          </Link>
        </div>
        {projects.length === 0 ? (
          <Card className="text-center py-10 text-muted">
            No projects yet.{" "}
            <Link to="/projects" className="text-primary hover:underline">
              Create one
            </Link>
          </Card>
        ) : (
          <div className="grid grid-cols-3 gap-4">
            {projects.slice(0, 6).map((p) => (
              <ProjectCard key={p.id} project={p} />
            ))}
          </div>
        )}
      </div>

      {/* Recent Runs */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-text">Recent Runs</h3>
          <Link to="/runs">
            <Button variant="ghost" size="sm">
              View all <ArrowRight size={14} />
            </Button>
          </Link>
        </div>
        <Card className="p-0 overflow-hidden">
          <div className="px-5">
            {recentRuns.length === 0 ? (
              <p className="text-muted text-sm text-center py-8">No runs yet.</p>
            ) : (
              recentRuns.map((run) => <RunRow key={run.id} run={run} />)
            )}
          </div>
        </Card>
      </div>
    </div>
  );
}
