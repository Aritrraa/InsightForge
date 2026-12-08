import { create } from 'zustand'

export const useWorkspaceStore = create((set) => ({
  investigations: [],
  activeInvestigationId: null,
  activeInvestigation: null,
  executions: {}, // Map of executionId -> executionData
  findings: {}, // Map of executionId -> finding
  evidence: [], // List of evidence for the active investigation
  
  setInvestigations: (investigations) => set({ investigations }),
  
  setActiveInvestigation: (id, data) => set({ 
    activeInvestigationId: id, 
    activeInvestigation: data 
  }),

  addExecution: (exec) => set((state) => ({
    executions: { ...state.executions, [exec.id]: exec }
  })),

  updateExecution: (execId, data) => set((state) => ({
    executions: {
      ...state.executions,
      [execId]: { ...state.executions[execId], ...data }
    }
  })),

  setFindings: (findingsArray) => {
    const findingsMap = {}
    findingsArray.forEach(f => {
      // Find the execution that produced this finding, or just map by finding id
      findingsMap[f.id] = f
    })
    set({ findings: findingsMap })
  },
  
  addFinding: (finding) => set((state) => ({
    findings: { ...state.findings, [finding.id]: finding }
  })),

  setEvidence: (evidence) => set({ evidence }),
  
  addEvidence: (evs) => set((state) => {
    const newEvidence = Array.isArray(evs) ? evs : [evs]
    const existing = state.evidence
    const existingIds = new Set(existing.map(e => e.id))
    const filtered = newEvidence.filter(e => !existingIds.has(e.id))
    return { evidence: [...existing, ...filtered] }
  })
}))
