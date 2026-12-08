import React, { useMemo, useEffect, useState } from 'react'
import { useWorkspaceStore } from '../../store/workspaceStore'
import { getExecutionSteps, getExecutionToolRuns } from '../../services/api/workspace'
import { Loader2, CheckCircle2, AlertCircle, Database, FileText, Activity } from 'lucide-react'
import clsx from 'clsx'

export default function ExecutionProgress({ investigationId }) {
  const { executions } = useWorkspaceStore()
  const [toolRuns, setToolRuns] = useState([])
  
  // Find the latest execution that is still running
  const activeExec = useMemo(() => {
    const invExecs = Object.values(executions).filter(ex => ex.investigation_id === investigationId)
    if (!invExecs.length) return null
    invExecs.sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    const latest = invExecs[0]
    
    if (['PLANNING', 'EXECUTING', 'COLLECTING_EVIDENCE', 'SYNTHESIZING', 'RECEIVED'].includes(latest.status)) {
      return latest
    }
    return null
  }, [executions, investigationId])

  useEffect(() => {
    if (!activeExec) return
    const fetchRuns = async () => {
      try {
        const runs = await getExecutionToolRuns(activeExec.id)
        setToolRuns(runs)
      } catch (err) {
        console.error("Failed to fetch tool runs", err)
      }
    }
    
    fetchRuns()
    let interval = setInterval(fetchRuns, 2000)
    return () => clearInterval(interval)
  }, [activeExec])

  if (!activeExec) return null

  const getStatusText = (status) => {
    switch (status) {
      case 'RECEIVED': return 'Initializing...'
      case 'PLANNING': return 'Understanding question & planning...'
      case 'EXECUTING': return 'Running analytical tools...'
      case 'COLLECTING_EVIDENCE': return 'Gathering evidence...'
      case 'SYNTHESIZING': return 'Generating final finding...'
      default: return 'Processing...'
    }
  }

  const getToolIcon = (name) => {
    if (name?.toLowerCase().includes('sql')) return <Database size={14} className="text-[#0B3D2E]" />
    if (name?.toLowerCase().includes('doc')) return <FileText size={14} className="text-[#0B3D2E]" />
    return <Activity size={14} className="text-[#0B3D2E]" />
  }

  return (
    <div className="flex justify-start max-w-4xl mx-auto w-full">
      <div className="bg-white border-2 border-[#0B3D2E]/20 p-4 w-[80%] max-w-[80%]">
        <div className="flex items-center gap-3 mb-4">
          <Loader2 className="animate-spin text-[#C75B12]" size={16} />
          <span className="text-sm font-bold text-[#0B3D2E]">{getStatusText(activeExec.status)}</span>
        </div>
        
        {toolRuns.length > 0 && (
          <div className="space-y-2 mt-4 pt-4 border-t border-gray-100">
            {toolRuns.map(run => (
              <div key={run.id} className="flex items-start gap-3 text-xs bg-gray-50 p-2 border border-gray-200">
                <div className="mt-0.5">{getToolIcon(run.tool_name)}</div>
                <div className="flex-1 min-w-0">
                  <div className="font-bold font-serif text-[#0B3D2E] truncate">{run.tool_name}</div>
                  <div className="text-gray-500 font-mono flex items-center gap-2">
                    {run.status === 'RUNNING' && <Loader2 size={10} className="animate-spin text-[#C75B12]" />}
                    {run.status === 'COMPLETED' && <CheckCircle2 size={10} className="text-green-600" />}
                    {run.status === 'FAILED' && <AlertCircle size={10} className="text-red-600" />}
                    <span className={clsx(
                      run.status === 'COMPLETED' && "text-green-700",
                      run.status === 'FAILED' && "text-red-700",
                      run.status === 'RUNNING' && "text-[#C75B12]"
                    )}>{run.status}</span>
                  </div>
                </div>
                {run.duration_ms !== null && (
                  <div className="text-gray-400 font-mono">{(run.duration_ms / 1000).toFixed(1)}s</div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
