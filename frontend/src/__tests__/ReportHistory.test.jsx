import React from 'react'
import { render, screen, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { vi, describe, it, expect } from 'vitest'
import ReportHistory from '../components/workspace/ReportHistory'
import * as api from '../services/api/workspace'

vi.mock('../services/api/workspace', () => ({
  getReports: vi.fn(),
  getReportDownloadUrl: vi.fn(id => `/mock-url/${id}`)
}))

describe('ReportHistory', () => {
  it('loads and displays reports correctly', async () => {
    api.getReports.mockResolvedValueOnce([
      { id: '1', title: 'PDF Report', report_type: 'pdf', status: 'COMPLETED', created_at: new Date().toISOString() },
      { id: '2', title: 'Excel Report', report_type: 'excel', status: 'FAILED', created_at: new Date().toISOString() },
      { id: '3', title: 'CSV Report', report_type: 'csv', status: 'GENERATING', created_at: new Date().toISOString() }
    ])

    render(<ReportHistory investigationId="inv-1" />)
    
    expect(screen.getByText('Loading reports...')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(screen.getByText('Report History')).toBeInTheDocument()
    })
    
    expect(screen.getByText('PDF Report')).toBeInTheDocument()
    expect(screen.getByText('Excel Report')).toBeInTheDocument()
    
    // Status checks
    expect(screen.getByText('Download')).toHaveAttribute('href', '/mock-url/1')
    expect(screen.getByText('Failed')).toBeInTheDocument()
    expect(screen.getByText('Generating...')).toBeInTheDocument()
  })
})
