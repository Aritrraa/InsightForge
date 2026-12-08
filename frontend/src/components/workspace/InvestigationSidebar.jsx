import React, { useEffect } from 'react'
import { useWorkspaceStore } from '../../store/workspaceStore'
import { getInvestigations, createInvestigation } from '../../services/api/workspace'
import { Plus, FolderOpen, MoreVertical } from 'lucide-react'
import clsx from 'clsx'

export default function InvestigationSidebar({ activeId, onSelect }) {
  const { investigations, setInvestigations } = useWorkspaceStore()

  useEffect(() => {
    const fetchInvs = async () => {
      try {
        const data = await getInvestigations()
        setInvestigations(data)
      } catch (e) {
        console.error("Failed to load investigations", e)
      }
    }
    fetchInvs()
  }, [setInvestigations])

  const handleCreate = async () => {
    try {
      const title = `New Investigation ${new Date().toLocaleDateString()}`
      const inv = await createInvestigation(title)
      setInvestigations([inv, ...investigations])
      onSelect(inv.id)
    } catch (e) {
      console.error("Failed to create", e)
    }
  }

  return (
    <div className="w-64 bg-[#FAF8F5] border-r-2 border-[#0B3D2E] flex flex-col flex-shrink-0">
      <div className="p-4 border-b-2 border-[#0B3D2E] flex items-center justify-between">
        <h2 className="font-bold text-[#0B3D2E] font-serif">Investigations</h2>
        <button 
          onClick={handleCreate}
          className="p-1 border border-[#0B3D2E] hover:bg-[#E6D5B8] transition-colors"
          title="New Investigation"
        >
          <Plus size={16} className="text-[#0B3D2E]" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {investigations.length === 0 ? (
          <div className="text-center p-4 text-xs text-[#1F1F1F]/60 font-mono">
            No investigations yet
          </div>
        ) : (
          investigations.map(inv => (
            <div 
              key={inv.id}
              onClick={() => onSelect(inv.id)}
              className={clsx(
                "p-3 border rounded-sm cursor-pointer transition-colors flex items-center gap-2",
                activeId === inv.id 
                  ? "border-[#0B3D2E] bg-[#E6D5B8] shadow-[2px_2px_0px_0px_#C75B12]" 
                  : "border-transparent hover:border-[#0B3D2E]/30"
              )}
            >
              <FolderOpen size={14} className={clsx("flex-shrink-0", activeId === inv.id ? "text-[#C75B12]" : "text-[#0B3D2E]")} />
              <div className="flex-1 min-w-0">
                <div className="text-sm font-bold truncate text-[#1F1F1F]">
                  {inv.title || 'Untitled'}
                </div>
                <div className="text-[10px] font-mono text-[#1F1F1F]/60 truncate">
                  {new Date(inv.created_at).toLocaleDateString()}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
