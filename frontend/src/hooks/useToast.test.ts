import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useToast } from "./useToast";

describe("useToast", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("starts with empty toasts", () => {
    const { result } = renderHook(() => useToast());
    expect(result.current.toasts).toEqual([]);
  });

  it("adds a toast", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("success", "Done!");
    });
    expect(result.current.toasts).toHaveLength(1);
    expect(result.current.toasts[0].type).toBe("success");
    expect(result.current.toasts[0].message).toBe("Done!");
  });

  it("adds multiple toasts with unique ids", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("success", "First");
      result.current.addToast("error", "Second");
    });
    expect(result.current.toasts).toHaveLength(2);
    expect(result.current.toasts[0].id).not.toBe(result.current.toasts[1].id);
  });

  it("removes a toast by id", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("warning", "Will be removed");
    });
    const toastId = result.current.toasts[0].id;
    act(() => {
      result.current.removeToast(toastId);
    });
    expect(result.current.toasts).toHaveLength(0);
  });

  it("auto-removes toast after 3 seconds", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("success", "Auto-dismiss");
    });
    expect(result.current.toasts).toHaveLength(1);

    act(() => {
      vi.advanceTimersByTime(3000);
    });
    expect(result.current.toasts).toHaveLength(0);
  });

  it("does not remove other toasts when one auto-dismisses", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("success", "First");
    });
    act(() => {
      vi.advanceTimersByTime(1500);
    });
    act(() => {
      result.current.addToast("error", "Second");
    });
    expect(result.current.toasts).toHaveLength(2);

    // First toast auto-dismisses at 3000ms
    act(() => {
      vi.advanceTimersByTime(1500);
    });
    expect(result.current.toasts).toHaveLength(1);
    expect(result.current.toasts[0].message).toBe("Second");
  });

  it("supports all toast types", () => {
    const { result } = renderHook(() => useToast());
    act(() => {
      result.current.addToast("success", "s");
      result.current.addToast("error", "e");
      result.current.addToast("warning", "w");
    });
    expect(result.current.toasts.map((t) => t.type)).toEqual([
      "success",
      "error",
      "warning",
    ]);
  });
});
