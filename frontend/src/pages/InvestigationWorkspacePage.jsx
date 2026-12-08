import React, { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useWorkspaceStore } from '../store/workspaceStore'
import {
  getInvestigations, getInvestigation, createInvestigation, attachSource, 
  submitQuery, getExecution, getExecutionSteps, getExecutionToolRuns, 
  getEvidence, getFindings, retryExecution
} from '../services/api/workspace'
import { subscribeToExecution } from '../services/sse/executionStream'

import InvestigationSidebar from '../components/workspace/InvestigationSidebar'
import SourceManager from '../components/workspace/SourceManager'
import QuestionComposer from '../components/workspace/QuestionComposer'
import ExecutionProgress from '../components/workspace/ExecutionProgress'
import FindingDisplay from '../components/workspace/FindingDisplay'
import EvidencePanel from '../components/workspace/EvidencePanel'
import { Loader2, Plus, RefreshCw, FolderSearch } from 'lucide-react'

import ExportMenu from '../components/workspace/ExportMenu'
import ReportHistory from '../components/workspace/ReportHistory'

export default function InvestigationWorkspacePage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const {
    activeInvestigation, setActiveInvestigation, 
    addExecution, updateExecution, setFindings, addFinding, setEvidence
  } = useWorkspaceStore()
  
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('history') // history or new-query
  const [reportRefreshTrigger, setReportRefreshTrigger] = useState(0)

  // Load Investigation details when ID changes
  useEffect(() => {
    if (!id) {
      setActiveInvestigation(null, null)
      return
    }
    const loadInvestigation = async () => {
      setLoading(true)
      try {
        const { listInvestigationExecutions } = await import('../services/api/workspace');
        const data = await getInvestigation(id)
        setActiveInvestigation(id, data)
        
        // Also fetch initial findings and evidence to populate history
        const f = await getFindings(id)
        setFindings(f)
        
        const ev = await getEvidence(id)
        setEvidence(ev)

        // Load historical executions for chronological timeline
        const execs = await listInvestigationExecutions(id)
        execs.forEach(exec => addExecution(exec))
        
      } catch (err) {
        console.error("Failed to load investigation", err)
      } finally {
        setLoading(false)
      }
    }
    loadInvestigation()
  }, [id, setActiveInvestigation, setFindings, setEvidence, addExecution])

  // Handle Query Submission
  const handleQuerySubmit = async (query, provider) => {
    if (!id) return
    const idempotencyKey = crypto.randomUUID()
    try {
      const exec = await submitQuery(id, query, idempotencyKey)
      addExecution(exec)
      
      // Start SSE listening
      subscribeToExecution(exec.id, {
        onEvent: (event) => {
          updateExecution(exec.id, { status: event.status })
        },
        onComplete: async (finalState) => {
          updateExecution(exec.id, { status: finalState.status })
          const ev = await getEvidence(id)
          setEvidence(ev)
          const findings = await getFindings(id)
          setFindings(findings)
        },
        onError: async (err) => {
          console.warn("SSE disconnected", err)
        }
      })
      
    } catch (err) {
      console.error("Query submission failed", err)
    }
  }

  return (
    <div className="flex h-[calc(100vh-4rem)] bg-[#F7F4ED] -m-6 sm:-m-8">
      
      {/* 1. LEFT SIDEBAR: Investigations */}
      <InvestigationSidebar activeId={id} onSelect={(invId) => navigate(`/investigations/${invId}`)} />
      
      <div className="flex-1 flex flex-col min-w-0 border-r-2 border-[#0B3D2E]">
        {/* Workspace Header */}
        <header className="bg-[#FAF8F5] border-b-2 border-[#0B3D2E] p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <FolderSearch className="text-[#0B3D2E]" size={24} />
            <h1 className="text-xl font-serif font-black text-[#0B3D2E]">
              {loading ? <Loader2 className="animate-spin text-[#C75B12]" /> : activeInvestigation?.title || 'No Investigation Selected'}
            </h1>
          </div>
          {id && (
            <div className="flex items-center gap-4">
              <ExportMenu investigationId={id} onReportGenerated={() => setReportRefreshTrigger(prev => prev + 1)} />
            </div>
          )}
        </header>

        {id ? (
          <div className="flex flex-1 overflow-hidden">
            {/* Center Area: Conversation & Composer */}
            <div className="flex-1 flex flex-col min-w-0 bg-[#F7F4ED]">
              
              {/* Secondary Source Area (Horizontal strip below header or integrated) */}
              <SourceManager investigationId={id} sources={activeInvestigation?.sources || []} />
              
              <div className="flex-1 overflow-y-auto p-4 space-y-6">
                {/* Render History / Findings / Executions */}
                <FindingDisplay investigationId={id} />
                
                {/* Active Executions Progress */}
                <ExecutionProgress investigationId={id} />
              </div>
              
              <div className="p-4 bg-[#FAF8F5] border-t-2 border-[#0B3D2E]">
                <QuestionComposer onSubmit={handleQuerySubmit} />
              </div>
            </div>
            
          </div>
        ) : (
          <div className="flex-1 flex items-center justify-center text-[#1F1F1F]/50">
            <div className="text-center">
              <FolderSearch size={48} className="mx-auto mb-4 opacity-50" />
              <h2 className="text-xl font-bold font-serif text-[#0B3D2E]">Select or Create an Investigation</h2>
              <p className="mt-2 font-mono text-sm">Use the sidebar to begin your analysis.</p>
            </div>
          </div>
        )}
      </div>

      {/* 3. RIGHT EVIDENCE PANEL */}
      {id && (
        <div className="w-80 bg-[#FAF8F5] border-l border-[#0B3D2E] flex-shrink-0 flex flex-col">
          <header className="p-3 border-b-2 border-[#0B3D2E] bg-[#E6D5B8]/30">
            <h3 className="font-bold font-serif text-[#0B3D2E]">Evidence Inspector</h3>
          </header>
          <div className="flex-1 overflow-y-auto">
            <EvidencePanel investigationId={id} />
          </div>
          <div className="p-4 border-t-2 border-[#0B3D2E] bg-white">
            <ReportHistory investigationId={id} refreshTrigger={reportRefreshTrigger} />
          </div>
        </div>
      )}
    </div>
  )
}
