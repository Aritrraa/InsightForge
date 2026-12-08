import React, { useState, useEffect } from 'react'
import { FileText, FileSpreadsheet, Plus, X, Loader2, AlertTriangle, FileCheck } from 'lucide-react'
import { attachSource } from '../../services/api/workspace'
import { useWorkspaceStore } from '../../store/workspaceStore'
import api from '../../utils/api' // For fetching available files

export default function SourceManager({ investigationId, sources }) {
  const { activeInvestigation, setActiveInvestigation } = useWorkspaceStore()
  const [showModal, setShowModal] = useState(false)
  const [availableFiles, setAvailableFiles] = useState([])
  
  useEffect(() => {
    if (showModal) {
      api.get('/api/files/').then(res => setAvailableFiles(res.data)).catch(console.error)
    }
  }, [showModal])

  const handleAttach = async (fileId) => {
    try {
      await attachSource(investigationId, fileId)
      // refresh the investigation to get updated sources
      const { data } = await api.get(`/api/v1/investigations/${investigationId}`)
      setActiveInvestigation(investigationId, data)
      setShowModal(false)
    } catch (e) {
      console.error(e)
    }
  }

  const renderStatus = (status) => {
    switch (status) {
      case 'READY': return <FileCheck size={12} className="text-[#0B3D2E]" />
      case 'PROCESSING': return <Loader2 size={12} className="text-[#C75B12] animate-spin" />
      case 'FAILED': return <AlertTriangle size={12} className="text-red-500" />
      default: return <Loader2 size={12} className="text-gray-400" />
    }
  }

  const getIcon = (type) => {
    return type?.toLowerCase().includes('csv') ? <FileSpreadsheet size={14} className="text-[#0B3D2E]" /> : <FileText size={14} className="text-[#0B3D2E]" />
  }

  return (
    <div className="bg-[#FAF8F5] border-b-2 border-[#0B3D2E] p-2 flex items-center gap-2 overflow-x-auto">
      <div className="text-xs font-black uppercase text-[#1F1F1F]/50 px-2 flex-shrink-0 font-mono tracking-widest">Sources</div>
      
      {sources.map(src => (
        <div key={src.id} className="flex items-center gap-2 px-2 py-1 bg-white border border-[#0B3D2E]/20 rounded-full flex-shrink-0 text-xs">
          {getIcon(src.file?.file_type)}
          <span className="font-medium text-[#1F1F1F] truncate max-w-[120px]" title={src.file?.original_name}>
            {src.file?.original_name}
          </span>
          <span className="ml-1" title={src.status}>{renderStatus(src.status)}</span>
        </div>
      ))}
      
      <button 
        onClick={() => setShowModal(true)}
        className="flex items-center gap-1 px-3 py-1 border border-dashed border-[#0B3D2E] hover:bg-[#E6D5B8] text-xs font-bold text-[#0B3D2E] rounded-full transition-colors flex-shrink-0"
      >
        <Plus size={12} /> Attach Source
      </button>

      {/* Attach Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
          <div className="bg-[#FAF8F5] border-2 border-[#0B3D2E] shadow-[4px_4px_0px_0px_#C75B12] w-full max-w-md p-4">
            <div className="flex items-center justify-between mb-4 pb-2 border-b-2 border-[#0B3D2E]">
              <h3 className="font-serif font-bold text-[#0B3D2E]">Attach Data Source</h3>
              <button onClick={() => setShowModal(false)}><X size={16} /></button>
            </div>
            
            <div className="max-h-[300px] overflow-y-auto space-y-2">
              {availableFiles.filter(f => !sources.find(s => s.file_id === f.id)).map(f => (
                <div key={f.id} className="flex items-center justify-between p-2 border border-[#0B3D2E]/20 hover:border-[#0B3D2E] transition-colors">
                  <div className="flex items-center gap-2 min-w-0">
                    {getIcon(f.file_type)}
                    <span className="text-sm truncate">{f.original_name}</span>
                  </div>
                  <button 
                    onClick={() => handleAttach(f.id)}
                    className="btn-primary py-1 px-2 text-[10px]"
                  >
                    Attach
                  </button>
                </div>
              ))}
              {availableFiles.length === 0 && (
                <div className="text-center text-sm p-4 opacity-50">No files available. Go to Data Files to upload.</div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
