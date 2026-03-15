import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { SubAgentSection } from '../SubAgentSection'

vi.mock('../../../api/agents', () => ({
  listAgents: vi.fn().mockResolvedValue({
    items: [
      { id: '2', name: 'Agent B', system_prompt: 'B prompt', sub_agents: [] },
      { id: '3', name: 'Agent C', system_prompt: 'C prompt', sub_agents: [] },
    ],
    total: 2, page: 1, limit: 100,
  }),
}))

function renderSection(props = {}) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const defaultProps = {
    currentAgentId: '1',
    subAgents: [],
    executionMode: 'autonomous' as const,
    parentAgentIds: [],
    onSubAgentsChange: vi.fn(),
    onExecutionModeChange: vi.fn(),
    ...props,
  }
  return render(
    <QueryClientProvider client={qc}>
      <SubAgentSection {...defaultProps} />
    </QueryClientProvider>
  )
}

describe('SubAgentSection', () => {
  it('renders section with title and add button', () => {
    renderSection()
    expect(screen.getByText('SubAgents')).toBeInTheDocument()
  })

  it('renders execution mode dropdown', () => {
    renderSection()
    expect(screen.getByDisplayValue('Autonomous (Claude 판단)')).toBeInTheDocument()
  })

  it('renders sub-agent chips when provided', () => {
    renderSection({
      subAgents: [{
        sub_agent_id: '2', sub_agent_name: 'Agent B', sub_agent_description: null,
        max_calls: 10, timeout_seconds: 300, condition: null, priority: 0,
      }],
    })
    expect(screen.getByText('Agent B')).toBeInTheDocument()
  })

  it('opens modal on add button click', async () => {
    renderSection()
    fireEvent.click(screen.getByText('추가'))
    expect(await screen.findByText('SubAgent 선택')).toBeInTheDocument()
  })
})
