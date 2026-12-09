import React from 'react'
import { render, screen } from '@testing-library/react'
import '@testing-library/jest-dom'
import { describe, it, expect, beforeEach } from 'vitest'
import EvidencePanel from '../components/workspace/EvidencePanel'
import FindingDisplay from '../components/workspace/FindingDisplay'
import { useWorkspaceStore } from '../store/workspaceStore'

describe('Investigation Workspace API/UI Contract', () => {
  beforeEach(() => {
    useWorkspaceStore.setState({
      activeInvestigationId: 'inv-1',
      executions: {},
      findings: {},
      evidence: [],
    })
  })

  it('filters evidence by investigation_id and renders backend lowercase types', () => {
    useWorkspaceStore.setState({
      evidence: [
        {
          id: 'ev-1',
          investigation_id: 'inv-1',
          evidence_type: 'sql_result',
          source_name: 'sales.csv',
          tool_used: 'structured_sql',
          location_json: { query: 'SELECT region, SUM(revenue) FROM sales GROUP BY region' },
          content_excerpt: 'North: 125000',
          created_at: '2026-12-09T10:00:00Z',
        },
        {
          id: 'ev-2',
          investigation_id: 'inv-2',
          evidence_type: 'document_chunk',
          source_name: 'secret_other.pdf',
          tool_used: 'document_retrieval',
          content_excerpt: 'Cross-investigation leak check',
          created_at: '2026-12-09T10:05:00Z',
        },
      ],
    })

    render(<EvidencePanel investigationId="inv-1" />)
    expect(screen.getByText('sales.csv')).toBeInTheDocument()
    expect(screen.getByText('structured_sql')).toBeInTheDocument()
    expect(screen.getByText(/SELECT region, SUM\(revenue\) FROM sales GROUP BY region/)).toBeInTheDocument()
    expect(screen.getByText(/North: 125000/)).toBeInTheDocument()
    expect(screen.queryByText('secret_other.pdf')).not.toBeInTheDocument()
    expect(screen.queryByText(/Cross-investigation leak check/)).not.toBeInTheDocument()
  })

  it('renders empty state when investigation has no evidence', () => {
    useWorkspaceStore.setState({
      evidence: [
        {
          id: 'ev-other',
          investigation_id: 'inv-other',
          evidence_type: 'sql_result',
          content_excerpt: 'Unrelated investigation item',
        },
      ],
    })

    render(<EvidencePanel investigationId="inv-1" />)
    expect(screen.getByText(/No evidence collected yet./i)).toBeInTheDocument()
  })

  it('renders canonical structured finding fields and falls back to body', () => {
    useWorkspaceStore.setState({
      executions: {
        'ex-1': {
          id: 'ex-1',
          investigation_id: 'inv-1',
          query: 'What is Q3 revenue?',
          status: 'COMPLETED',
          finding_id: 'f-structured',
          started_at: '2026-12-09T10:00:00Z',
        },
        'ex-2': {
          id: 'ex-2',
          investigation_id: 'inv-1',
          query: 'Any legacy notes?',
          status: 'COMPLETED',
          finding_id: 'f-body-only',
          started_at: '2026-12-09T10:05:00Z',
        },
      },
      findings: {
        'f-structured': {
          id: 'f-structured',
          summary: 'Revenue rose 18% in Q3.',
          key_points: ['North led total sales.', 'Refund rate stayed under 2%.'],
          limitations: 'October data preliminary.',
          evidence_ids: ['ev-1'],
        },
        'f-body-only': {
          id: 'f-body-only',
          body: 'Legacy plain text finding body.',
          evidence_ids: [],
        },
      },
    })

    render(<FindingDisplay investigationId="inv-1" />)
    expect(screen.getByText(/Revenue rose 18% in Q3./i)).toBeInTheDocument()
    expect(screen.getByText(/North led total sales./i)).toBeInTheDocument()
    expect(screen.getByText(/October data preliminary./i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Ref 1/i })).toBeInTheDocument()
    expect(screen.getByText(/Legacy plain text finding body./i)).toBeInTheDocument()
  })
})
