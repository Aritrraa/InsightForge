import React, { useEffect, useState } from 'react'
import { Key, Trash2, CheckCircle, Eye, EyeOff, Loader2, ExternalLink, Zap, Star } from 'lucide-react'
import toast from 'react-hot-toast'
import { authAPI } from '../utils/api'
import { useAuthStore } from '../store'

const PROVIDERS = [
  {
    id: 'groq',
    name: 'Groq',
    badge: 'IMPLEMENTED • RECOMMENDED',
    tagline: 'Ultra-fast • Free tier • No credit card needed',
    desc: 'Primary active LLM inference backend for investigations, agents, SQL generation, and sentiment classification.',
    link: 'https://console.groq.com',
    linkLabel: 'Get free key at console.groq.com',
    placeholder: 'gsk_...',
    color: 'green',
    models: 'qwen/qwen3.8-27b (configurable via GROQ_MODEL)',
    highlight: true,
    planned: false,
  },
  {
    id: 'gemini',
    name: 'Google Gemini',
    badge: 'IMPLEMENTED • RAG EMBEDDINGS',
    tagline: 'Free tier • Required for document vector indexing',
    desc: 'Active backend provider for document embeddings (gemini-embedding-2) and optional chat/agent synthesis.',
    link: 'https://aistudio.google.com/app/apikey',
    linkLabel: 'Get free key at aistudio.google.com',
    placeholder: 'AIza...',
    color: 'blue',
    models: 'gemini-1.5-flash, gemini-embedding-2',
    highlight: false,
    planned: false,
  },
  {
    id: 'openai',
    name: 'OpenAI',
    badge: 'PLANNED',
    tagline: 'GPT-4o • Planned integration (not yet active)',
    desc: 'Planned for a future release. Currently active backend providers are Groq and Google Gemini.',
    link: 'https://platform.openai.com/api-keys',
    linkLabel: 'OpenAI API overview',
    placeholder: 'sk-...',
    color: 'purple',
    models: 'Planned: gpt-4o, gpt-4o-mini',
    highlight: false,
    planned: true,
  },
]

const COLOR = {
  green:  { badge: 'bg-editorial-primary/10 text-editorial-primary border-editorial-primary/30', border: 'border-editorial-primary/30', ring: 'ring-editorial-primary/20' },
  blue:   { badge: 'bg-editorial-accent text-editorial-primary border-editorial-primary/30',   border: 'border-editorial-primary/20',      ring: '' },
  purple: { badge: 'bg-editorial-secondary/15 text-editorial-secondary border-editorial-secondary/30', border: 'border-editorial-primary/20',  ring: '' },
}

export default function SettingsPage() {
  const { user } = useAuthStore()
  const [activeKeys, setActiveKeys] = useState([])
  const [keyInputs, setKeyInputs] = useState({})
  const [showKey, setShowKey] = useState({})
  const [saving, setSaving] = useState({})
  const [deleting, setDeleting] = useState({})

  useEffect(() => {
    authAPI.listApiKeys().then(({ data }) => setActiveKeys(data)).catch(() => {})
  }, [])

  const isActive = (provider) => activeKeys.some(k => k.provider === provider)

  const handleSave = async (provider) => {
    const key = keyInputs[provider]?.trim()
    if (!key) return toast.error('Paste an API key first')
    setSaving(p => ({ ...p, [provider]: true }))
    try {
      await authAPI.saveApiKey(provider, key)
      toast.success(`✅ ${provider} key saved and encrypted!`)
      setKeyInputs(p => ({ ...p, [provider]: '' }))
      authAPI.listApiKeys().then(({ data }) => setActiveKeys(data))
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Save failed')
    } finally {
      setSaving(p => ({ ...p, [provider]: false }))
    }
  }

  const handleDelete = async (provider) => {
    setDeleting(p => ({ ...p, [provider]: true }))
    try {
      await authAPI.deleteApiKey(provider)
      toast.success(`${provider} key removed`)
      setActiveKeys(prev => prev.filter(k => k.provider !== provider))
    } catch {
      toast.error('Delete failed')
    } finally {
      setDeleting(p => ({ ...p, [provider]: false }))
    }
  }

  const connectedCount = activeKeys.length

  return (
    <div className="p-6 max-w-3xl mx-auto">
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-xl font-bold text-editorial-primary font-serif">Settings</h1>
        <p className="text-sm text-editorial-text/70 mt-0.5">Configure your AI providers to unlock all modules</p>
      </div>

      {/* Profile card */}
      <div className="card mb-6 flex items-center gap-4">
        <div className="w-12 h-12 rounded-full bg-editorial-primary border-2 border-editorial-primary flex items-center justify-center text-lg font-bold text-[#F7F4ED] flex-shrink-0 font-serif">
          {user?.name?.[0]?.toUpperCase()}
        </div>
        <div className="flex-1">
          <div className="font-bold text-editorial-primary">{user?.name}</div>
          <div className="text-sm text-editorial-text/70 font-mono">{user?.email}</div>
        </div>
        <div className="flex items-center gap-2">
          <span className="badge-blue capitalize">{user?.role}</span>
          {connectedCount > 0 && (
            <span className="badge-green flex items-center gap-1 font-mono">
              <CheckCircle size={10} /> {connectedCount} key{connectedCount > 1 ? 's' : ''} active
            </span>
          )}
        </div>
      </div>

      {/* Quick setup banner — shown when no keys connected */}
      {connectedCount === 0 && (
        <div className="mb-6 rounded-lg border border-editorial-primary/30 bg-editorial-accent/25 p-4 shadow-[2px_2px_0px_0px_#0B3D2E]">
          <div className="flex items-start gap-3">
            <Zap size={18} className="text-editorial-primary mt-0.5 flex-shrink-0" />
            <div>
              <div className="text-sm font-bold text-editorial-primary font-mono uppercase mb-1">
                Step 1 — Add your Groq API key to get started (free, 30 seconds)
              </div>
              <ol className="text-xs text-editorial-text/80 space-y-1 list-decimal list-inside font-mono">
                <li>Go to <a href="https://console.groq.com" target="_blank" rel="noreferrer" className="text-editorial-secondary underline hover:text-[#0B3D2E] font-bold">console.groq.com</a> → Sign up (free, no card)</li>
                <li>Click <strong className="text-editorial-primary">API Keys</strong> in the sidebar → <strong className="text-editorial-primary">Create API Key</strong></li>
                <li>Copy the key (starts with <code className="text-editorial-secondary bg-editorial-accent/40 px-1 rounded">gsk_</code>)</li>
                <li>Paste it below and click <strong className="text-editorial-primary">Save Key</strong></li>
              </ol>
            </div>
          </div>
        </div>
      )}

      {/* API Key Cards */}
      <div className="mb-2">
        <div className="flex items-center gap-2 mb-4">
          <Key size={15} className="text-editorial-secondary" />
          <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider">AI Provider API Keys</h2>
          <span className="text-xs text-editorial-text/60 ml-1 font-mono font-bold">— Bring Your Own Key (BYOK)</span>
        </div>

        <div className="space-y-3">
          {PROVIDERS.map(({ id, name, badge, tagline, desc, link, linkLabel, placeholder, color, models, highlight, planned }) => {
            const active = isActive(id)
            const c = COLOR[color]
            return (
              <div key={id} className={`card p-4 transition-all ${
                highlight && !active
                  ? 'border-editorial-primary bg-editorial-accent/10 shadow-[3px_3px_0px_0px_#C75B12]'
                  : active
                  ? 'border-editorial-primary bg-editorial-accent/20'
                  : 'border-editorial-primary/30 bg-[#FAF8F5]'
              }`}>
                {/* Provider header */}
                <div className="flex items-start justify-between gap-3 mb-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="text-sm font-bold text-editorial-primary font-mono uppercase">{name}</span>
                      <span className={`text-xs font-medium px-2 py-0.5 rounded border font-mono ${c.badge}`}>
                        {highlight && <Star size={9} className="inline mr-1" />}{badge}
                      </span>
                      {active && (
                        <span className="badge-green flex items-center gap-1 text-xs font-mono">
                          <CheckCircle size={10} /> Connected
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-editorial-secondary font-bold font-mono mt-0.5">{tagline}</div>
                    <div className="text-xs text-editorial-text/75 mt-1 font-mono">{desc}</div>
                    <div className="text-xs text-editorial-text/60 mt-1 font-mono">
                      Models: <span className="font-bold">{models}</span>
                    </div>
                  </div>
                  {active && (
                    <button
                      onClick={() => handleDelete(id)}
                      disabled={deleting[id]}
                      className="btn-danger text-xs py-1.5 px-3 flex-shrink-0"
                    >
                      {deleting[id]
                        ? <Loader2 size={12} className="animate-spin" />
                        : <Trash2 size={12} />
                      }
                      Remove
                    </button>
                  )}
                </div>

                {/* Get key link */}
                <a
                  href={link}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs text-editorial-secondary hover:text-editorial-primary font-bold underline font-mono mb-3"
                >
                  <ExternalLink size={11} /> {linkLabel}
                </a>

                {/* Input row — only if implemented and not yet connected */}
                {!active && !planned && (
                  <div className="flex gap-2 mt-1">
                    <div className="relative flex-1">
                      <input
                        type={showKey[id] ? 'text' : 'password'}
                        className="input pr-10 text-xs font-mono bg-[#F7F4ED]"
                        placeholder={placeholder}
                        value={keyInputs[id] || ''}
                        onChange={e => setKeyInputs(p => ({ ...p, [id]: e.target.value }))}
                        onKeyDown={e => e.key === 'Enter' && handleSave(id)}
                      />
                      <button
                        type="button"
                        onClick={() => setShowKey(p => ({ ...p, [id]: !p[id] }))}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-editorial-primary/70 hover:text-editorial-primary"
                      >
                        {showKey[id] ? <EyeOff size={13} /> : <Eye size={13} />}
                      </button>
                    </div>
                    <button
                      onClick={() => handleSave(id)}
                      disabled={saving[id] || !keyInputs[id]?.trim()}
                      className={`flex-shrink-0 flex items-center gap-1.5 text-xs font-mono font-bold px-4 py-2 rounded border-2 shadow-[2px_2px_0px_0px_#0B3D2E] transition-all disabled:opacity-40 disabled:cursor-not-allowed ${
                        highlight
                          ? 'bg-editorial-secondary text-editorial-bg border-editorial-primary hover:bg-[#FAF8F5] hover:text-[#0B3D2E] hover:translate-y-[1px]'
                          : 'btn-primary'
                      }`}
                    >
                      {saving[id] ? <Loader2 size={13} className="animate-spin" /> : <Key size={13} />}
                      Save Key
                    </button>
                  </div>
                )}

                {planned && (
                  <div className="mt-1 p-2.5 rounded border border-editorial-primary/20 bg-editorial-accent/10 text-xs text-editorial-text/75 font-mono">
                    Provider adapter planned for a future release. Select Groq or Google Gemini above for live backend execution.
                  </div>
                )}

                {active && (
                  <div className="flex items-center gap-2 mt-1 text-xs text-editorial-text/70 font-mono">
                    <CheckCircle size={12} className="text-editorial-primary" />
                    Key stored and encrypted. This provider is ready to use in Chat, Agents, and RAG.
                  </div>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* Security note */}
      <div className="card bg-editorial-accent/10 border-editorial-primary/20 mt-5">
        <h3 className="text-xs font-bold text-editorial-primary font-mono uppercase tracking-widest mb-3">Security & Privacy</h3>
        <ul className="space-y-1.5 text-xs text-editorial-text/75 font-mono">
          <li>🔒 Keys are encrypted with Fernet symmetric encryption before being stored in the database</li>
          <li>🔑 Only you can access your keys — they're scoped to your user account</li>
          <li>🚫 Your keys are never logged, sent to third parties, or visible in API responses</li>
          <li>⚡ Groq is free with no credit card required — ideal for development and demos</li>
          <li>🔄 You can switch providers per-request in Chat, Agents, and RAG modules</li>
        </ul>
      </div>
    </div>
  )
}
