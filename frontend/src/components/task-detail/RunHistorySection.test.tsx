import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { RunHistorySection, formatDuration } from "./RunHistorySection";
import type { WorkflowRun } from "../../types";

function makeRun(overrides: Partial<WorkflowRun> & { id: string; run_number: number }): WorkflowRun {
  return {
    workflow_id: "w1", status: "done", context: {},
    created_at: "2026-03-15T10:00:00Z",
    started_at: "2026-03-15T10:00:00Z",
    finished_at: "2026-03-15T10:02:30Z",
    step_executions: [],
    ...overrides,
  };
}

describe("formatDuration", () => {
  it("returns empty string when startedAt is null", () => {
    expect(formatDuration(null, "2026-03-15T10:00:00Z")).toBe("");
  });

  it("returns empty string when finishedAt is null", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", null)).toBe("");
  });

  it("formats seconds only", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:00:45Z")).toBe("45s");
  });

  it("formats minutes and seconds", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:02:30Z")).toBe("2m 30s");
  });

  it("formats zero seconds", () => {
    expect(formatDuration("2026-03-15T10:00:00Z", "2026-03-15T10:00:00Z")).toBe("0s");
  });
});

describe("RunHistorySection", () => {
  it("renders empty state when no runs", () => {
    render(<RunHistorySection runs={[]} />);
    expect(screen.getByText(/실행 기록이 없습니다/)).toBeInTheDocument();
  });

  it("renders run entries with run number and status", () => {
    const runs = [
      makeRun({ id: "r1", run_number: 1, status: "done" }),
      makeRun({ id: "r2", run_number: 2, status: "running" }),
    ];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("Run #1")).toBeInTheDocument();
    expect(screen.getByText("Run #2")).toBeInTheDocument();
    expect(screen.getByText("done")).toBeInTheDocument();
    expect(screen.getByText("running")).toBeInTheDocument();
  });

  it("displays duration when started and finished", () => {
    const runs = [makeRun({ id: "r1", run_number: 1 })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("2m 30s")).toBeInTheDocument();
  });

  it("does not display duration when not finished", () => {
    const runs = [makeRun({ id: "r1", run_number: 1, finished_at: null })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.queryByText(/\dm/)).not.toBeInTheDocument();
  });

  it("limits display to 10 most recent runs", () => {
    const runs = Array.from({ length: 15 }, (_, i) =>
      makeRun({ id: `r${i}`, run_number: i + 1 })
    );
    render(<RunHistorySection runs={runs} />);
    const items = screen.getAllByText(/Run #/);
    expect(items).toHaveLength(10);
  });

  it("shows the heading", () => {
    const runs = [makeRun({ id: "r1", run_number: 1 })];
    render(<RunHistorySection runs={runs} />);
    expect(screen.getByText("실행 기록")).toBeInTheDocument();
  });
});
