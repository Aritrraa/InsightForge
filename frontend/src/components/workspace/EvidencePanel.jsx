import React, { useMemo } from 'react'
import { useWorkspaceStore } from '../../store/workspaceStore'
import { Database, FileText, TrendingUp, Shield, MessageSquare, AlertCircle } from 'lucide-react'

// Placeholder chart imports - we'll create these next
import SqlTableEvidence from './evidenceTypes/SqlTableEvidence'
import ChartEvidence from './evidenceTypes/ChartEvidence' 

export default function EvidencePanel({ investigationId }) {
  const { evidence } = useWorkspaceStore()

  const invEvidence = useMemo(() => {
    return evidence.filter(e => e.investigation_id === investigationId)
      .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
  }, [evidence, investigationId])

  if (invEvidence.length === 0) {
    return (
      <div className="p-6 text-center text-[#1F1F1F]/40 text-sm font-mono mt-10">
        No evidence collected yet.
      </div>
    )
  }

  const renderEvidenceContent = (ev) => {
    const normType = (ev.evidence_type || '').toUpperCase()
    const normalizedEv = { ...ev, evidence_type: normType }
    switch (normType) {
      case 'SQL_RESULT': {
        const hasStructuredTable =
          Array.isArray(ev.location_json) ||
          Boolean(ev.location_json?.rows && ev.location_json?.columns) ||
          Array.isArray(ev.location_json?.data)
        return (
          <div className="space-y-2">
            {ev.location_json?.query && (
              <div className="bg-[#FAF8F5] border border-[#0B3D2E]/20 p-2 text-[10px] font-mono text-[#0B3D2E] overflow-x-auto">
                {ev.location_json.query}
              </div>
            )}
            {hasStructuredTable && <SqlTableEvidence data={ev.location_json} />}
            {ev.content_excerpt && (
              <div className="bg-white border border-[#0B3D2E]/20 p-2 text-xs font-mono whitespace-pre-wrap overflow-auto max-h-48 text-[#1F1F1F]">
                {ev.content_excerpt}
              </div>
            )}
          </div>
        )
      }
      case 'DOCUMENT_CHUNK':
      case 'DOCUMENT_EXCERPT':
        return (
          <div className="bg-white border border-[#0B3D2E]/20 p-3 text-sm font-serif">
            <div className="text-[10px] uppercase font-mono text-[#1F1F1F]/60 mb-2 border-b pb-1">Excerpt</div>
            <p className="italic text-[#1F1F1F] leading-relaxed">"{ev.content_excerpt || JSON.stringify(ev.location_json)}"</p>
          </div>
        )
      case 'FORECAST_RESULT':
      case 'ANOMALY_RESULT':
      case 'SENTIMENT_RESULT': {
        const hasChartData =
          Array.isArray(ev.location_json) ||
          Array.isArray(ev.location_json?.data) ||
          (normType === 'SENTIMENT_RESULT' && ev.location_json && ('positive' in ev.location_json || 'negative' in ev.location_json))
        return (
          <div className="space-y-2">
            {hasChartData && <ChartEvidence evidence={normalizedEv} />}
            {ev.content_excerpt && (
              <div className="bg-white border border-[#0B3D2E]/20 p-2 text-xs font-mono text-[#1F1F1F] leading-relaxed">
                {ev.content_excerpt}
              </div>
            )}
          </div>
        )
      }
      default:
        return (
          <div className="space-y-2">
            {ev.content_excerpt && (
              <div className="bg-white border border-[#0B3D2E]/20 p-2 text-xs font-mono text-[#1F1F1F]">
                {ev.content_excerpt}
              </div>
            )}
            {ev.location_json && (
              <div className="bg-gray-50 p-2 text-xs font-mono overflow-auto max-h-40 border">
                {JSON.stringify(ev.location_json, null, 2)}
              </div>
            )}
          </div>
        )
    }
  }

  const getIcon = (type) => {
    switch ((type || '').toUpperCase()) {
      case 'SQL_RESULT': return <Database size={14} className="text-[#C75B12]" />
      case 'DOCUMENT_CHUNK':
      case 'DOCUMENT_EXCERPT': return <FileText size={14} className="text-[#0B3D2E]" />
      case 'FORECAST_RESULT': return <TrendingUp size={14} className="text-[#0B3D2E]" />
      case 'ANOMALY_RESULT': return <Shield size={14} className="text-red-500" />
      case 'SENTIMENT_RESULT': return <MessageSquare size={14} className="text-blue-500" />
      default: return <AlertCircle size={14} />
    }
  }

  return (
    <div className="p-3 space-y-4">
      {invEvidence.map(ev => {
        const normType = (ev.evidence_type || '').toUpperCase()
        return (
        <div 
          key={ev.id} 
          id={`evidence-${ev.id}`}
          className="bg-[#F7F4ED] border-2 border-[#0B3D2E] shadow-[2px_2px_0px_0px_#0B3D2E] overflow-hidden group hover:shadow-[2px_2px_0px_0px_#C75B12] transition-shadow"
        >
          <div className="bg-[#FAF8F5] border-b-2 border-[#0B3D2E] p-2 flex items-center justify-between">
            <div className="flex items-center gap-2">
              {getIcon(ev.evidence_type)}
              <span className="text-xs font-bold text-[#0B3D2E] truncate w-40">
                {ev.source_name || ev.source_file?.original_name || normType}
              </span>
            </div>
            <span className="text-[9px] font-mono font-bold text-[#C75B12] bg-[#C75B12]/10 px-1 rounded">
              {ev.tool_used || normType}
            </span>
          </div>
          
          <div className="p-2">
            {ev.summary && (
              <p className="text-xs text-[#1F1F1F] font-medium mb-3">{ev.summary}</p>
            )}
            
            {renderEvidenceContent(ev)}
          </div>
        </div>
        )
      })}
    </div>
  )
}
