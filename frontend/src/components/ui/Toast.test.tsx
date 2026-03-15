import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ToastContainer } from "./Toast";
import type { ToastMessage } from "../../hooks/useToast";

describe("ToastContainer", () => {
  it("renders nothing when toasts is empty", () => {
    const { container } = render(
      <ToastContainer toasts={[]} onRemove={vi.fn()} />
    );
    expect(container.innerHTML).toBe("");
  });

  it("renders toast messages", () => {
    const toasts: ToastMessage[] = [
      { id: "1", type: "success", message: "Success!" },
      { id: "2", type: "error", message: "Error!" },
    ];
    render(<ToastContainer toasts={toasts} onRemove={vi.fn()} />);
    expect(screen.getByText("Success!")).toBeInTheDocument();
    expect(screen.getByText("Error!")).toBeInTheDocument();
  });

  it("calls onRemove when close button is clicked", async () => {
    const onRemove = vi.fn();
    const toasts: ToastMessage[] = [
      { id: "toast-1", type: "warning", message: "Warning!" },
    ];
    render(<ToastContainer toasts={toasts} onRemove={onRemove} />);

    const closeBtn = screen.getByRole("button");
    await userEvent.click(closeBtn);
    expect(onRemove).toHaveBeenCalledWith("toast-1");
  });

  it("applies correct styles for each toast type", () => {
    const toasts: ToastMessage[] = [
      { id: "1", type: "success", message: "s" },
      { id: "2", type: "error", message: "e" },
      { id: "3", type: "warning", message: "w" },
    ];
    render(<ToastContainer toasts={toasts} onRemove={vi.fn()} />);

    const successEl = screen.getByText("s").closest("div");
    const errorEl = screen.getByText("e").closest("div");
    const warningEl = screen.getByText("w").closest("div");

    expect(successEl?.className).toContain("bg-green-50");
    expect(errorEl?.className).toContain("bg-red-50");
    expect(warningEl?.className).toContain("bg-yellow-50");
  });
});
