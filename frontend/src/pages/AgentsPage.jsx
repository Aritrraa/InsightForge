import React, { useEffect, useState } from 'react'
import { Brain, Play, Loader2, ChevronDown, ChevronRight, Zap } from 'lucide-react'
import toast from 'react-hot-toast'
import { agentsAPI, filesAPI } from '../utils/api'

const AGENT_ICONS = {
  'Data Analyst': '📊',
  'Forecast Agent': '📈',
  'Sentiment Agent': '💬',
  'Anomaly Agent': '🚨',
  'CEO Advisor': '🎯',
}

const SAMPLE_QUESTIONS = [
  'How is the overall business performing?',
  'Why is revenue decreasing and what should we do?',
  'What are the biggest risks in our data?',
  'Give me an executive summary of this dataset',
  'What actions should management take this quarter?',
]

export default function AgentsPage() {
  const [question, setQuestion] = useState('')
  const [provider, setProvider] = useState('groq')
  const [files, setFiles] = useState([])
  const [selectedFiles, setSelectedFiles] = useState([])
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const [expandedAgent, setExpandedAgent] = useState('CEO Advisor')

  useEffect(() => {
    filesAPI.list().then(({ data }) => setFiles(data.filter(f => f.is_processed && !f.error)))
  }, [])

  const handleRun = async () => {
    if (!question.trim()) return toast.error('Enter a question for the AI agents')
    setRunning(true); setResult(null)
    try {
      const { data } = await agentsAPI.analyze({
        question,
        file_ids: selectedFiles.length ? selectedFiles : null,
        provider,
      })
      setResult(data)
      toast.success('Multi-agent analysis complete!')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Agent analysis failed')
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <div className="flex items-center gap-2 mb-1">
          <Brain size={20} className="text-editorial-secondary" />
          <h1 className="text-xl font-bold text-editorial-primary font-serif">AI Agent Team</h1>
        </div>
        <p className="text-sm text-editorial-text/70">LangGraph multi-agent system — 5 specialized AI agents collaborate to answer complex business questions</p>
      </div>

      {/* Agent Cards */}
      <div className="grid grid-cols-5 gap-3 mb-6">
        {[
          { name: 'Data Analyst', desc: 'KPIs & trends', color: 'blue' },
          { name: 'Forecast Agent', desc: 'Revenue outlook', color: 'green' },
          { name: 'Sentiment Agent', desc: 'Customer voice', color: 'yellow' },
          { name: 'Anomaly Agent', desc: 'Risk & fraud', color: 'red' },
          { name: 'CEO Advisor', desc: 'Executive synthesis', color: 'purple' },
        ].map(agent => (
          <div key={agent.name} className="card text-center p-3 border-editorial-primary/20">
            <div className="text-2xl mb-1">{AGENT_ICONS[agent.name]}</div>
            <div className="text-xs font-bold text-editorial-primary font-mono uppercase">{agent.name}</div>
            <div className="text-[10px] text-editorial-text/60 mt-0.5">{agent.desc}</div>
          </div>
        ))}
      </div>

      {/* Input */}
      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Ask the Agent Team</h2>

        <textarea
          className="input resize-none mb-3"
          rows={3}
          placeholder="e.g. How is the business performing? What are the main risks and opportunities?"
          value={question}
          onChange={e => setQuestion(e.target.value)}
        />

        {/* Sample questions */}
        <div className="flex flex-wrap gap-2 mb-4">
          {SAMPLE_QUESTIONS.map(q => (
            <button key={q} onClick={() => setQuestion(q)}
              className="text-xs bg-editorial-accent/20 border border-editorial-primary/25 rounded-full px-3 py-1 text-editorial-text font-mono hover:bg-editorial-accent hover:text-editorial-primary hover:border-editorial-primary transition-all shadow-[1px_1px_0px_0px_#0B3D2E]">
              {q}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-4 flex-wrap">
          <div className="flex items-center gap-2">
            <label className="text-xs font-bold text-editorial-text/80 font-mono uppercase">Provider:</label>
            <select className="select py-1.5 text-xs w-28" value={provider} onChange={e => setProvider(e.target.value)}>
              <option value="groq">Groq (Llama 3) ⚡</option>
              <option value="gemini">Google Gemini</option>
            </select>
          </div>

          <div className="flex items-center gap-2 flex-wrap">
            <label className="text-xs font-bold text-editorial-text/80 font-mono uppercase">Files:</label>
            {files.slice(0, 4).map(f => (
              <label key={f.id} className="flex items-center gap-1.5 cursor-pointer font-mono text-xs font-medium text-editorial-text/80">
                <input type="checkbox" className="accent-[#0B3D2E] w-3 h-3"
                  checked={selectedFiles.includes(f.id)}
                  onChange={e => setSelectedFiles(prev =>
                    e.target.checked ? [...prev, f.id] : prev.filter(id => id !== f.id)
                  )} />
                <span className="truncate max-w-28">{f.original_name}</span>
              </label>
            ))}
          </div>

          <button onClick={handleRun} disabled={running} className="btn-primary ml-auto shadow-[2px_2px_0px_0px_#C75B12]">
            {running
              ? <><Loader2 size={15} className="animate-spin" /> Agents working...</>
              : <><Zap size={15} /> Run All Agents</>
            }
          </button>
        </div>

        {running && (
          <div className="mt-4 space-y-2 font-mono text-xs font-medium">
            {['Data Analyst', 'Forecast Agent', 'Sentiment Agent', 'Anomaly Agent', 'CEO Advisor'].map((agent, i) => (
              <div key={agent} className="flex items-center gap-3">
                <div className="spinner w-3 h-3 flex-shrink-0" style={{ animationDelay: `${i * 0.3}s` }} />
                <span className="text-editorial-text/70">{AGENT_ICONS[agent]} {agent} analyzing...</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Results */}
      {result && (
        <div className="space-y-4">
          {/* Executive Summary */}
          <div className="card border-editorial-primary/30 bg-editorial-accent/20 shadow-[3px_3px_0px_0px_#0B3D2E]">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-lg">🎯</span>
              <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider">CEO Executive Summary</h3>
            </div>
            <p className="text-sm text-editorial-text leading-relaxed whitespace-pre-wrap font-medium">{result.executive_summary}</p>
          </div>

          {/* Individual Agent Reports */}
          <div className="space-y-2">
            {Object.entries(result.agent_reports).map(([key, content]) => {
              const labels = {
                data_analyst: '📊 Data Analyst Report',
                forecast: '📈 Forecast Agent Report',
                sentiment: '💬 Sentiment Agent Report',
                anomaly: '🚨 Anomaly Agent Report',
              }
              const label = labels[key] || key
              const isExpanded = expandedAgent === key
              return (
                <div key={key} className="card">
                  <button
                    onClick={() => setExpandedAgent(isExpanded ? null : key)}
                    className="flex items-center gap-2 w-full text-left"
                  >
                    <span className="text-sm font-bold text-editorial-primary font-mono uppercase flex-1">{label}</span>
                    {isExpanded ? <ChevronDown size={15} className="text-editorial-primary" /> : <ChevronRight size={15} className="text-editorial-primary" />}
                  </button>
                  {isExpanded && content && (
                    <p className="mt-3 text-sm text-editorial-text leading-relaxed whitespace-pre-wrap border-t border-editorial-primary/10 pt-3 font-medium">
                      {content}
                    </p>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
