import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// ─── Auth Store ────────────────────────────────────────────────────────────
export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      user: null,
      isAuthenticated: false,

      login: (token, user) => {
        localStorage.setItem('token', token)
        set({ token, user, isAuthenticated: true })
      },

      logout: () => {
        localStorage.removeItem('token')
        localStorage.removeItem('user')
        useChatStore.getState().clearChat()
        set({ token: null, user: null, isAuthenticated: false })
        window.location.href = '/login'
      },

      updateUser: (user) => set({ user }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({ token: state.token, user: state.user, isAuthenticated: state.isAuthenticated }),
    }
  )
)

// ─── App Store (files, active file, etc.) ──────────────────────────────────
export const useAppStore = create((set, get) => ({
  files: [],
  activeFile: null,
  sidebarOpen: true,

  setFiles: (files) => set({ files }),
  addFile: (file) => set((s) => ({ files: [file, ...s.files] })),
  removeFile: (id) => set((s) => ({ files: s.files.filter(f => f.id !== id) })),
  setActiveFile: (file) => set({ activeFile: file }),
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
}))

// ─── Chat Store (persistent chat state) ─────────────────────────────────────
export const useChatStore = create(
  persist(
    (set) => ({
      sessions: [],
      activeSession: null,
      messages: [],
      input: '',
      selectedFiles: [],
      provider: 'groq',

      setSessions: (sessions) => set({ sessions }),
      setActiveSession: (activeSession) => set({ activeSession }),
      setMessages: (messages) => set({ messages }),
      setInput: (input) => set({ input }),
      setSelectedFiles: (selectedFiles) => set({ selectedFiles }),
      setProvider: (provider) => set({ provider }),
      
      clearChat: () => set({
        sessions: [],
        activeSession: null,
        messages: [],
        input: '',
        selectedFiles: [],
        provider: 'groq'
      })
    }),
    {
      name: 'chat-storage',
      partialize: (state) => ({
        sessions: state.sessions,
        activeSession: state.activeSession,
        messages: state.messages,
        input: state.input,
        selectedFiles: state.selectedFiles,
        provider: state.provider
      })
    }
  )
)

// ─── Notification helper ────────────────────────────────────────────────────
export const useNotify = () => {
  // Uses react-hot-toast
  const toast = (msg, type = 'success') => {
    import('react-hot-toast').then(({ default: t }) => {
      if (type === 'success') t.success(msg)
      else if (type === 'error') t.error(msg)
      else t(msg)
    })
  }
  return toast
}
