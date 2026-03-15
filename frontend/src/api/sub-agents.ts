import { apiFetch } from './client'
import type { SubAgentConfig } from '../types'

interface SubAgentCreateData {
  sub_agent_id: string
  max_calls?: number
  timeout_seconds?: number
  condition?: string | null
}

interface SubAgentUpdateData {
  max_calls?: number
  timeout_seconds?: number
  condition?: string | null
  priority?: number
}

export function listSubAgents(agentId: string): Promise<SubAgentConfig[]> {
  return apiFetch(`/agents/${agentId}/sub-agents`)
}

export function addSubAgent(agentId: string, data: SubAgentCreateData): Promise<SubAgentConfig> {
  return apiFetch(`/agents/${agentId}/sub-agents`, {
    method: 'POST',
    body: JSON.stringify(data),
  })
}

export function updateSubAgent(agentId: string, subAgentId: string, data: SubAgentUpdateData): Promise<SubAgentConfig> {
  return apiFetch(`/agents/${agentId}/sub-agents/${subAgentId}`, {
    method: 'PATCH',
    body: JSON.stringify(data),
  })
}

export function deleteSubAgent(agentId: string, subAgentId: string): Promise<void> {
  return apiFetch(`/agents/${agentId}/sub-agents/${subAgentId}`, {
    method: 'DELETE',
  })
}

export function reorderSubAgents(agentId: string, orderedSubAgentIds: string[]): Promise<void> {
  return apiFetch(`/agents/${agentId}/sub-agents/reorder`, {
    method: 'POST',
    body: JSON.stringify({ ordered_sub_agent_ids: orderedSubAgentIds }),
  })
}

export async function saveSubAgents(
  agentId: string,
  original: SubAgentConfig[],
  updated: SubAgentConfig[]
): Promise<void> {
  const originalIds = new Set(original.map((sa) => sa.sub_agent_id))
  const updatedIds = new Set(updated.map((sa) => sa.sub_agent_id))

  // Delete removed
  for (const sa of original) {
    if (!updatedIds.has(sa.sub_agent_id)) {
      await deleteSubAgent(agentId, sa.sub_agent_id)
    }
  }

  // Add new
  for (const sa of updated) {
    if (!originalIds.has(sa.sub_agent_id)) {
      await addSubAgent(agentId, {
        sub_agent_id: sa.sub_agent_id,
        max_calls: sa.max_calls,
        timeout_seconds: sa.timeout_seconds,
        condition: sa.condition,
      })
    }
  }

  // Update changed
  for (const sa of updated) {
    if (originalIds.has(sa.sub_agent_id)) {
      const orig = original.find((o) => o.sub_agent_id === sa.sub_agent_id)
      if (
        orig &&
        (orig.max_calls !== sa.max_calls ||
          orig.timeout_seconds !== sa.timeout_seconds ||
          orig.condition !== sa.condition)
      ) {
        await updateSubAgent(agentId, sa.sub_agent_id, {
          max_calls: sa.max_calls,
          timeout_seconds: sa.timeout_seconds,
          condition: sa.condition,
        })
      }
    }
  }
}
