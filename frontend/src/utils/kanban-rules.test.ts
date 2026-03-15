import { describe, it, expect } from "vitest";
import {
  isValidTransition,
  getTransitionAction,
  DRAGGABLE_STATUSES,
  DROPPABLE_STATUSES,
} from "./kanban-rules";
import type { TaskStatus } from "../types";

const ALL_STATUSES: TaskStatus[] = [
  "pending",
  "running",
  "paused",
  "done",
  "failed",
];

describe("isValidTransition", () => {
  const validCases: [TaskStatus, TaskStatus][] = [
    ["pending", "running"],
    ["running", "paused"],
    ["paused", "running"],
  ];

  it.each(validCases)("allows %s → %s", (from, to) => {
    expect(isValidTransition(from, to)).toBe(true);
  });

  it("rejects same-status transitions", () => {
    for (const status of ALL_STATUSES) {
      expect(isValidTransition(status, status)).toBe(false);
    }
  });

  it("rejects all invalid transitions (22 cases)", () => {
    const validSet = new Set(validCases.map(([f, t]) => `${f}->${t}`));
    for (const from of ALL_STATUSES) {
      for (const to of ALL_STATUSES) {
        if (from === to) continue;
        if (validSet.has(`${from}->${to}`)) continue;
        expect(isValidTransition(from, to)).toBe(false);
      }
    }
  });

  // Explicit cases for blocked transitions
  it("rejects pending → paused", () => {
    expect(isValidTransition("pending", "paused")).toBe(false);
  });

  it("rejects pending → done", () => {
    expect(isValidTransition("pending", "done")).toBe(false);
  });

  it("rejects pending → failed", () => {
    expect(isValidTransition("pending", "failed")).toBe(false);
  });

  it("rejects done → pending", () => {
    expect(isValidTransition("done", "pending")).toBe(false);
  });

  it("rejects done → running", () => {
    expect(isValidTransition("done", "running")).toBe(false);
  });

  it("rejects failed → pending", () => {
    expect(isValidTransition("failed", "pending")).toBe(false);
  });

  it("rejects failed → running", () => {
    expect(isValidTransition("failed", "running")).toBe(false);
  });

  it("rejects running → pending", () => {
    expect(isValidTransition("running", "pending")).toBe(false);
  });

  it("rejects running → done", () => {
    expect(isValidTransition("running", "done")).toBe(false);
  });

  it("rejects running → failed", () => {
    expect(isValidTransition("running", "failed")).toBe(false);
  });
});

describe("getTransitionAction", () => {
  it("returns 'run' for pending → running", () => {
    expect(getTransitionAction("pending", "running")).toBe("run");
  });

  it("returns 'pause' for running → paused", () => {
    expect(getTransitionAction("running", "paused")).toBe("pause");
  });

  it("returns 'resume' for paused → running", () => {
    expect(getTransitionAction("paused", "running")).toBe("resume");
  });

  it("returns null for all invalid transitions", () => {
    expect(getTransitionAction("pending", "done")).toBeNull();
    expect(getTransitionAction("done", "pending")).toBeNull();
    expect(getTransitionAction("failed", "running")).toBeNull();
    expect(getTransitionAction("pending", "paused")).toBeNull();
    expect(getTransitionAction("running", "pending")).toBeNull();
  });

  it("returns null for same-status", () => {
    for (const status of ALL_STATUSES) {
      expect(getTransitionAction(status, status)).toBeNull();
    }
  });
});

describe("DRAGGABLE_STATUSES", () => {
  it("includes pending, running, paused", () => {
    expect(DRAGGABLE_STATUSES).toContain("pending");
    expect(DRAGGABLE_STATUSES).toContain("running");
    expect(DRAGGABLE_STATUSES).toContain("paused");
  });

  it("excludes done and failed", () => {
    expect(DRAGGABLE_STATUSES).not.toContain("done");
    expect(DRAGGABLE_STATUSES).not.toContain("failed");
  });

  it("has exactly 3 items", () => {
    expect(DRAGGABLE_STATUSES).toHaveLength(3);
  });
});

describe("DROPPABLE_STATUSES", () => {
  it("includes running and paused", () => {
    expect(DROPPABLE_STATUSES).toContain("running");
    expect(DROPPABLE_STATUSES).toContain("paused");
  });

  it("excludes done, failed, and pending", () => {
    expect(DROPPABLE_STATUSES).not.toContain("done");
    expect(DROPPABLE_STATUSES).not.toContain("failed");
    expect(DROPPABLE_STATUSES).not.toContain("pending");
  });

  it("has exactly 2 items", () => {
    expect(DROPPABLE_STATUSES).toHaveLength(2);
  });
});
