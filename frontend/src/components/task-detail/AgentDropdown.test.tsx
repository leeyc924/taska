import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AgentDropdown } from "./AgentDropdown";
import type { Agent } from "../../types";

function makeAgent(id: string, name: string): Agent {
  return {
    id, name, system_prompt: "", model: "sonnet-4-6",
    mcp_servers: [], skills: [], tools: [], max_tokens: 4096, temperature: 0.7,
    can_spawn_sub: false, max_sub_agents: 0, default_timeout_ms: 300000,
    prompt_name: null, prompt_label: null, created_at: "", updated_at: "",
  };
}

const agents = [makeAgent("a1", "code-analyzer"), makeAgent("a2", "refactorer")];

describe("AgentDropdown", () => {
  it("renders agent options in select", () => {
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={false} />);
    expect(screen.getByText("code-analyzer")).toBeInTheDocument();
    expect(screen.getByText("refactorer")).toBeInTheDocument();
  });

  it("calls onAdd with selected agent id", async () => {
    const onAdd = vi.fn();
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={onAdd} disabled={false} />);

    await user.selectOptions(screen.getByRole("combobox"), "a2");
    await user.click(screen.getByRole("button", { name: /추가/i }));

    expect(onAdd).toHaveBeenCalledWith("a2");
  });

  it("does not call onAdd when no agent selected", async () => {
    const onAdd = vi.fn();
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={onAdd} disabled={false} />);

    await user.click(screen.getByRole("button", { name: /추가/i }));
    expect(onAdd).not.toHaveBeenCalled();
  });

  it("resets selection after add", async () => {
    const user = userEvent.setup();
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={false} />);

    const select = screen.getByRole("combobox") as HTMLSelectElement;
    await user.selectOptions(select, "a2");
    await user.click(screen.getByRole("button", { name: /추가/i }));

    expect(select.value).toBe("");
  });

  it("disables select and button when disabled", () => {
    render(<AgentDropdown agents={agents} onAdd={vi.fn()} disabled={true} />);
    expect(screen.getByRole("combobox")).toBeDisabled();
    expect(screen.getByRole("button", { name: /추가/i })).toBeDisabled();
  });

  it("shows only placeholder when agents list is empty", () => {
    render(<AgentDropdown agents={[]} onAdd={vi.fn()} disabled={false} />);
    const select = screen.getByRole("combobox") as HTMLSelectElement;
    expect(select.options).toHaveLength(1);
  });
});
