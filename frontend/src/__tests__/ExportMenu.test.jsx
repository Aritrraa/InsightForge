import React from 'react'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import '@testing-library/jest-dom'
import { vi, describe, it, expect } from 'vitest'
import ExportMenu from '../components/workspace/ExportMenu'
import * as api from '../services/api/workspace'

vi.mock('../services/api/workspace', () => ({
  generateReport: vi.fn()
}))

describe('ExportMenu', () => {
  it('renders and opens menu on click', () => {
    render(<ExportMenu investigationId="inv-1" />)
    const btn = screen.getByText('Export')
    fireEvent.click(btn)
    
    expect(screen.getByText('PDF Report')).toBeInTheDocument()
    expect(screen.getByText('Excel Workbook')).toBeInTheDocument()
    expect(screen.getByText('CSV Data')).toBeInTheDocument()
  })

  it('triggers PDF generation API and handles loading state', async () => {
    api.generateReport.mockResolvedValueOnce({ status: 'COMPLETED' })
    const onGenerated = vi.fn()
    
    render(<ExportMenu investigationId="inv-1" onReportGenerated={onGenerated} />)
    fireEvent.click(screen.getByText('Export'))
    fireEvent.click(screen.getByText('PDF Report'))
    
    expect(screen.getByText('Generating...')).toBeInTheDocument()
    
    await waitFor(() => {
      expect(api.generateReport).toHaveBeenCalledWith("inv-1", expect.objectContaining({ format: 'pdf' }))
      expect(onGenerated).toHaveBeenCalled()
    })
    
    expect(screen.queryByText('Generating...')).not.toBeInTheDocument()
    expect(screen.getByText('Export')).toBeInTheDocument()
  })
})
