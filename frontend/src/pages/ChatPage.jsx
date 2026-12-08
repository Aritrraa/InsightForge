import React, { useEffect, useState, useRef } from 'react'
import { Send, Bot, User, Plus, Trash2, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { ragAPI, filesAPI } from '../utils/api'
import { useChatStore } from '../store'
import clsx from 'clsx'

export default function ChatPage() {
  const {
    sessions, setSessions,
    activeSession, setActiveSession,
    messages, setMessages,
    input, setInput,
    selectedFiles, setSelectedFiles,
    provider, setProvider
  } = useChatStore()

  const [sending, setSending] = useState(false)
  const [files, setFiles] = useState([])
  const bottomRef = useRef(null)

  useEffect(() => {
    ragAPI.sessions().then(({ data }) => setSessions(data)).catch(() => {})
    filesAPI.list().then(({ data }) => setFiles(data.filter(f => f.is_processed && !f.error))).catch(() => {})
  }, [setSessions])

  useEffect(() => {
    if (activeSession) {
      ragAPI.messages(activeSession).then(({ data }) => setMessages(data)).catch(() => {})
    } else {
      setMessages([])
    }
  }, [activeSession, setMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || sending) return
    const text = input.trim()
    setInput('')
    setSending(true)

    // Optimistic update
    setMessages([...messages, { id: Date.now(), role: 'user', content: text }])

    try {
      const { data } = await ragAPI.chat({
        session_id: activeSession,
        message: text,
        file_ids: selectedFiles.length ? selectedFiles : null,
        provider,
      })
      if (!activeSession) {
        setActiveSession(data.session_id)
        ragAPI.sessions().then(({ data: s }) => setSessions(s))
      }
      setMessages([
        ...messages.filter(m => typeof m.id !== 'number'),
        { id: Date.now(), role: 'user', content: text },
        { id: Date.now() + 1, role: 'assistant', content: data.answer }
      ])
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Chat failed')
      setMessages(messages.filter(m => typeof m.id !== 'number'))
    } finally {
      setSending(false)
    }
  }

  const handleNewChat = () => { setActiveSession(null); setMessages([]) }

  const handleDeleteSession = async (id) => {
    await ragAPI.deleteSession(id).catch(() => {})
    setSessions(sessions.filter(s => s.id !== id))
    if (activeSession === id) handleNewChat()
  }

  return (
    <div className="flex h-[calc(100vh-140px)] border-2 border-[#0B3D2E] rounded-lg overflow-hidden card p-0">
      {/* Session Sidebar */}
      <div className="w-56 bg-[#FAF8F5] border-r-2 border-[#0B3D2E] flex flex-col flex-shrink-0">
        <div className="p-3 border-b-2 border-[#0B3D2E]">
          <button onClick={handleNewChat} className="btn-primary w-full justify-center text-xs py-2 shadow-[2px_2px_0px_0px_#C75B12]">
            <Plus size={14} /> New Chat
          </button>
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {sessions.map(s => (
            <div
              key={s.id}
              onClick={() => setActiveSession(s.id)}
              className={clsx(
                'group flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer text-xs transition-all border border-transparent',
                activeSession === s.id
                  ? 'bg-[#0B3D2E] text-[#F7F4ED] font-bold shadow-[2px_2px_0px_0px_#C75B12]'
                  : 'text-[#1F1F1F] hover:bg-[#E6D5B8]/40 hover:border-[#0B3D2E]/20'
              )}
            >
              <Bot size={13} className="flex-shrink-0" />
              <span className="flex-1 truncate">{s.title}</span>
              <button onClick={e => { e.stopPropagation(); handleDeleteSession(s.id) }}
                className={clsx(
                  'opacity-0 group-hover:opacity-100 transition-all',
                  activeSession === s.id ? 'text-[#F7F4ED]/70 hover:text-[#C75B12]' : 'text-gray-500 hover:text-red-600'
                )}>
                <Trash2 size={11} />
              </button>
            </div>
          ))}
          {sessions.length === 0 && <p className="text-xs text-[#1F1F1F]/60 px-3 py-4">No chats yet</p>}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col bg-[#F7F4ED]">
        {/* Controls */}
        <div className="border-b-2 border-[#0B3D2E] bg-[#FAF8F5] px-4 py-2.5 flex items-center gap-3 flex-wrap">
          <span className="text-xs font-bold text-[#1F1F1F]/80">Provider:</span>
          <select className="select py-1 text-xs w-28 bg-[#FAF8F5] text-[#1F1F1F] border-[#0B3D2E]" value={provider} onChange={e => setProvider(e.target.value)}>
            <option value="groq">Groq (Llama 3) ⚡</option>
            <option value="gemini">Google Gemini</option>
          </select>
          <span className="text-xs font-bold text-[#1F1F1F]/80 ml-2">Context files:</span>
          {files.slice(0, 5).map(f => (
            <label key={f.id} className="flex items-center gap-1.5 cursor-pointer">
              <input type="checkbox" className="accent-[#0B3D2E] w-3 h-3"
                checked={selectedFiles.includes(f.id)}
                onChange={e => setSelectedFiles(
                  e.target.checked ? [...selectedFiles, f.id] : selectedFiles.filter(id => id !== f.id)
                )} />
              <span className="text-xs text-[#1F1F1F]/70 hover:text-[#0B3D2E] truncate max-w-24 font-mono font-medium">{f.original_name}</span>
            </label>
          ))}
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center p-6">
              <div className="w-16 h-16 bg-[#0B3D2E]/10 border-2 border-dashed border-[#0B3D2E]/30 rounded-full flex items-center justify-center mb-4">
                <Bot size={32} className="text-[#0B3D2E]" />
              </div>
              <h3 className="text-[#0B3D2E] text-lg font-serif font-bold">Ask anything about your data</h3>
              <p className="text-xs text-[#1F1F1F]/70 mt-2 max-w-sm">
                Upload files, add them to chat context above, then ask questions like "What caused the revenue decline?" or "Summarize customer feedback."
              </p>
              <div className="mt-6 flex flex-wrap gap-2 justify-center max-w-lg">
                {['What are the top revenue months?', 'Summarize the data', 'What are key trends?'].map(q => (
                  <button key={q} onClick={() => setInput(q)}
                    className="text-xs bg-[#FAF8F5] border-2 border-[#0B3D2E] rounded-lg px-3 py-1.5 text-[#1F1F1F] font-mono hover:bg-[#E6D5B8] hover:translate-y-[-1px] transition-all shadow-[2px_2px_0px_0px_#0B3D2E]">
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((msg, i) => (
            <div key={msg.id || i} className={`flex gap-3 ${msg.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}>
              <div className={`w-7 h-7 border border-[#0B3D2E] rounded-md flex items-center justify-center flex-shrink-0 shadow-[1px_1px_0px_0px_#0B3D2E] ${
                msg.role === 'user' ? 'bg-[#C75B12]' : 'bg-[#0B3D2E]'
              }`}>
                {msg.role === 'user' ? <User size={13} className="text-[#F7F4ED]" /> : <Bot size={13} className="text-[#F7F4ED]" />}
              </div>
              <div className={`max-w-2xl ${msg.role === 'user' ? 'chat-user shadow-[2px_2px_0px_0px_#0B3D2E]' : 'chat-assistant shadow-[2px_2px_0px_0px_#C75B12]'}`}>
                <p className="text-[#1F1F1F] whitespace-pre-wrap leading-relaxed font-medium">{msg.content}</p>
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex gap-3">
              <div className="w-7 h-7 bg-[#0B3D2E] border border-[#0B3D2E] rounded-md flex items-center justify-center flex-shrink-0 shadow-[1px_1px_0px_0px_#0B3D2E]">
                <Bot size={13} className="text-[#F7F4ED]" />
              </div>
              <div className="chat-assistant shadow-[2px_2px_0px_0px_#C75B12] flex items-center gap-2">
                <Loader2 size={14} className="animate-spin text-[#0B3D2E]" />
                <span className="text-[#1F1F1F]/60 text-xs font-mono font-bold uppercase">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div className="border-t-2 border-[#0B3D2E] p-4 bg-[#FAF8F5]">
          <div className="flex gap-3">
            <input
              className="input flex-1 bg-[#F7F4ED]"
              placeholder="Ask a question about your data..."
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && !e.shiftKey && handleSend()}
            />
            <button onClick={handleSend} disabled={sending || !input.trim()} className="btn-primary px-4 shadow-[2px_2px_0px_0px_#C75B12]">
              {sending ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
            </button>
          </div>
          <p className="text-[10px] font-mono font-bold text-[#1F1F1F]/55 mt-2 uppercase tracking-wide">Press Enter to send • Add files via "Data Files" page → "Add to Chat"</p>
        </div>
      </div>
    </div>
  )
}
