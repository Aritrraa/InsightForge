import React from 'react'
import { render, screen, waitFor, act } from '@testing-library/react'
import '@testing-library/jest-dom'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import ExecutionProgress from '../components/workspace/ExecutionProgress'
import FindingDisplay from '../components/workspace/FindingDisplay'
import { useWorkspaceStore } from '../store/workspaceStore'
import * as api from '../services/api/workspace'

vi.mock('../services/api/workspace', () => ({
  getExecutionToolRuns: vi.fn(),
  retryExecution: vi.fn()
}))

describe('Workspace UX', () => {
  beforeEach(() => {
    useWorkspaceStore.setState({
      activeInvestigationId: 'inv-1',
      executions: {},
      findings: {},
      evidence: []
    })
  })

  it('renders FAILED execution UX and allows retry', async () => {
    useWorkspaceStore.setState({
      executions: {
        'exec-1': { id: 'exec-1', investigation_id: 'inv-1', status: 'FAILED', error_message: 'Network Timeout' }
      }
    })
    
    render(<FindingDisplay investigationId="inv-1" />)
    expect(screen.getByText(/An unexpected error occurred during execution/i)).toBeInTheDocument()
    expect(screen.getByText(/Retry Analysis/i)).toBeInTheDocument()
  })

  it('renders PARTIAL execution UX safely', async () => {
    useWorkspaceStore.setState({
      executions: {
        'exec-1': { id: 'exec-1', investigation_id: 'inv-1', status: 'PARTIAL', finding_id: 'find-1' }
      },
      findings: {
        'find-1': { id: 'find-1', summary: 'Partial results shown.', evidence_links: [] }
      }
    })
    
    render(<FindingDisplay investigationId="inv-1" />)
    expect(screen.getAllByText(/PARTIAL/i)[0]).toBeInTheDocument()
    expect(screen.getByText(/Partial results shown./i)).toBeInTheDocument()
  })

  it('polls tool runs for active executions', async () => {
    useWorkspaceStore.setState({
      executions: {
        'exec-1': { id: 'exec-1', investigation_id: 'inv-1', status: 'EXECUTING', created_at: new Date().toISOString() }
      }
    })

    api.getExecutionToolRuns.mockResolvedValue([
      { id: 'tr-1', tool_name: 'SQL_Tool', status: 'COMPLETED', duration_ms: 1000 },
      { id: 'tr-2', tool_name: 'Forecast_Tool', status: 'RUNNING', duration_ms: null }
    ])

    render(<ExecutionProgress investigationId="inv-1" />)
    
    await waitFor(() => {
      expect(api.getExecutionToolRuns).toHaveBeenCalledWith('exec-1')
      expect(screen.getByText('SQL_Tool')).toBeInTheDocument()
      expect(screen.getByText('Forecast_Tool')).toBeInTheDocument()
    })
  })
})
