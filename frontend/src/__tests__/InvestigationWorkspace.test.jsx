import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { vi, describe, it, expect, beforeEach } from 'vitest'
import { MemoryRouter, Routes, Route } from 'react-router-dom'
import InvestigationWorkspacePage from '../pages/InvestigationWorkspacePage'
import { useWorkspaceStore } from '../store/workspaceStore'

// Mock the API layer completely
vi.mock('../services/api/workspace', () => ({
  getInvestigations: vi.fn(() => Promise.resolve([{ id: 'inv-1', title: 'Test Inv' }])),
  getInvestigation: vi.fn(() => Promise.resolve({ id: 'inv-1', title: 'Test Inv' })),
  listInvestigationSources: vi.fn(() => Promise.resolve([])),
  listInvestigationExecutions: vi.fn(() => Promise.resolve([])),
  getEvidence: vi.fn(() => Promise.resolve([])),
  getFindings: vi.fn(() => Promise.resolve([])),
  submitQuery: vi.fn(() => Promise.resolve({ id: 'exec-1', status: 'PLANNING' })),
  executeInvestigation: vi.fn(() => Promise.resolve({ id: 'exec-1', status: 'PLANNING' })),
  getReports: vi.fn(() => Promise.resolve([])),
  generateReport: vi.fn(),
  downloadReport: vi.fn()
}))

// Mock SSE
vi.mock('../services/sse/executionStream', () => ({
  subscribeToExecution: vi.fn((id, cbs) => {
    // immediately trigger complete
    setTimeout(() => {
      cbs.onEvent({ status: 'EXECUTING' })
      cbs.onComplete({ status: 'COMPLETED' })
    }, 10)
    return () => {}
  })
}))

describe('InvestigationWorkspacePage', () => {
  beforeEach(() => {
    useWorkspaceStore.setState({
      investigations: [],
      activeInvestigationId: null,
      activeInvestigation: null,
      executions: {},
      findings: {},
      evidence: []
    })
  })

  it('renders empty state when no ID is present', () => {
    render(
      <MemoryRouter initialEntries={['/investigations']}>
        <Routes>
          <Route path="/investigations" element={<InvestigationWorkspacePage />} />
        </Routes>
      </MemoryRouter>
    )
    expect(screen.getByText(/Select or Create an Investigation/i)).toBeInTheDocument()
  })

  it('loads investigation and allows query submission', async () => {
    const { container } = render(
      <MemoryRouter initialEntries={['/investigations/inv-1']}>
        <Routes>
          <Route path="/investigations/:id" element={<InvestigationWorkspacePage />} />
        </Routes>
      </MemoryRouter>
    )
    
    // Header should show title
    await waitFor(() => {
      expect(screen.getByText('Test Inv')).toBeInTheDocument()
    })

    // Submit a query
    const input = screen.getByPlaceholderText(/Ask a question/i)
    fireEvent.change(input, { target: { value: 'Why did revenue decline?' } })
    
    const submitBtn = container.querySelector('button[type="submit"]')
    fireEvent.click(submitBtn)

    // Store should have execution
    await waitFor(() => {
      const execs = useWorkspaceStore.getState().executions
      expect(execs['exec-1']).toBeDefined()
    })
  })
})
