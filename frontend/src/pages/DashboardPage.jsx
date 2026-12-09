import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Files, TrendingUp, MessageSquare, Bot, BarChart3, Shield, FileText, ArrowRight, Upload, Zap } from 'lucide-react'
import { useAuthStore } from '../store'
import { filesAPI, forecastAPI, sentimentAPI, anomalyAPI } from '../utils/api'

const MODULE_CARDS = [
  { path: '/files',     label: 'Upload Data',        desc: 'CSV, Excel, PDF, DOCX',         icon: Upload,       color: 'blue' },
  { path: '/analytics', label: 'Analytics Dashboard',desc: 'KPIs, charts, trends',           icon: BarChart3,    color: 'indigo' },
  { path: '/forecast',  label: 'Revenue Forecast',   desc: 'XGBoost time-series models',      icon: TrendingUp,   color: 'green' },
  { path: '/sentiment', label: 'Sentiment Analysis', desc: 'Groq LLM on customer reviews',    icon: MessageSquare,color: 'yellow' },
  { path: '/anomaly',   label: 'Anomaly Detection',  desc: 'Isolation Forest alerts',        icon: Shield,       color: 'red' },
  { path: '/chat',      label: 'RAG Chatbot',         desc: 'Ask questions about your data', icon: Bot,          color: 'purple' },
  { path: '/agents',    label: 'AI Agent Team',       desc: 'Collaborative multi-agent analysis',icon: Zap,         color: 'orange' },
  { path: '/reports',   label: 'Generate Reports',    desc: 'PDF & PowerPoint auto-export',  icon: FileText,     color: 'pink' },
]

const COLOR_MAP = {
  blue:   'bg-blue-500/10 text-blue-400 border-blue-500/20',
  indigo: 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
  green:  'bg-green-500/10 text-green-400 border-green-500/20',
  yellow: 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
  red:    'bg-red-500/10 text-red-400 border-red-500/20',
  purple: 'bg-purple-500/10 text-purple-400 border-purple-500/20',
  orange: 'bg-orange-500/10 text-orange-400 border-orange-500/20',
  pink:   'bg-pink-500/10 text-pink-400 border-pink-500/20',
}

export default function DashboardPage() {
  const { user } = useAuthStore()
  const navigate = useNavigate()
  const [stats, setStats] = useState({ files: 0, forecasts: 0, sentiments: 0, anomalies: 0 })
  const [recentFiles, setRecentFiles] = useState([])

  useEffect(() => {
    Promise.allSettled([
      filesAPI.list(),
      forecastAPI.history(),
      sentimentAPI.history(),
      anomalyAPI.history(),
    ]).then(([files, forecasts, sentiments, anomalies]) => {
      const fileData = files.status === 'fulfilled' ? files.value.data : []
      setRecentFiles(fileData.slice(0, 5))
      setStats({
        files: fileData.length,
        forecasts: forecasts.status === 'fulfilled' ? forecasts.value.data.length : 0,
        sentiments: sentiments.status === 'fulfilled' ? sentiments.value.data.length : 0,
        anomalies: anomalies.status === 'fulfilled' ? anomalies.value.data.length : 0,
      })
    })
  }, [])

  const hour = new Date().getHours()
  const greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening'

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-editorial-primary font-serif">
          {greeting}, {user?.name?.split(' ')[0]} 👋
        </h1>
        <p className="text-editorial-text/70 text-sm mt-1">
          Welcome to your AI-powered business intelligence platform
        </p>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {[
          { label: 'Data Files',    value: stats.files,      icon: Files,        color: 'text-editorial-primary' },
          { label: 'Forecasts Run', value: stats.forecasts,  icon: TrendingUp,   color: 'text-editorial-secondary' },
          { label: 'Sentiment Jobs',value: stats.sentiments, icon: MessageSquare,color: 'text-editorial-primary/80' },
          { label: 'Anomaly Scans', value: stats.anomalies,  icon: Shield,       color: 'text-editorial-secondary/80' },
        ].map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="stat-card">
            <Icon size={18} className={color} />
            <div className="stat-value mt-2">{value}</div>
            <div className="stat-label">{label}</div>
          </div>
        ))}
      </div>

      {/* Module Grid */}
      <div className="mb-8">
        <h2 className="text-xs font-mono font-bold text-[#0B3D2E]/80 uppercase tracking-widest mb-4">Modules</h2>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {MODULE_CARDS.map(({ path, label, desc, icon: Icon, color }) => (
            <button
              key={path}
              onClick={() => navigate(path)}
              className="card-hover text-left group p-4"
            >
              <div className={`inline-flex items-center justify-center w-9 h-9 rounded-lg border mb-3 ${COLOR_MAP[color]}`}>
                <Icon size={17} />
              </div>
              <div className="text-sm font-bold text-editorial-primary group-hover:text-editorial-secondary transition-colors font-mono uppercase">{label}</div>
              <div className="text-xs text-editorial-text/75 mt-1">{desc}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Recent Files + Quick Start */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Files */}
        <div className="card">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-editorial-primary uppercase tracking-wider font-mono">Recent Files</h3>
            <button onClick={() => navigate('/files')} className="text-xs text-editorial-secondary hover:text-editorial-primary font-mono font-bold flex items-center gap-1">
              View all <ArrowRight size={12} />
            </button>
          </div>
          {recentFiles.length === 0 ? (
            <div className="text-center py-8">
              <Upload size={32} className="text-editorial-primary/30 mx-auto mb-3" />
              <p className="text-sm text-editorial-text/60">No files uploaded yet</p>
              <button onClick={() => navigate('/files')} className="btn-primary mt-3 mx-auto">
                Upload Your First File
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              {recentFiles.map(f => (
                <div key={f.id} className="flex items-center gap-3 py-2 border-b border-editorial-primary/10 last:border-0">
                  <div className="w-8 h-8 bg-editorial-accent/30 border border-editorial-primary/20 rounded-lg flex items-center justify-center text-xs font-bold text-editorial-primary uppercase flex-shrink-0 font-mono">
                    {f.file_type?.slice(0, 3)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm text-editorial-text font-bold truncate">{f.original_name}</div>
                    <div className="text-xs text-[#1F1F1F]/60 font-mono">
                      {f.is_processed ? (f.error ? 'Failed to process' : `${f.row_count?.toLocaleString()} rows`) : 'Processing...'}
                      {f.data_quality_score && !f.error ? ` • ${f.data_quality_score}% quality` : ''}
                    </div>
                  </div>
                  <span className={f.is_processed ? (f.error ? 'badge-red' : 'badge-green') : 'badge-yellow'}>
                    {f.is_processed ? (f.error ? 'Error' : 'Ready') : 'Processing'}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Start Guide */}
        <div className="card">
          <h3 className="text-sm font-bold text-editorial-primary uppercase tracking-wider font-mono mb-4">Quick Start Guide</h3>
          <div className="space-y-3">
            {[
              { step: 1, text: 'Go to Settings and add your Gemini or Groq API key', done: false },
              { step: 2, text: 'Upload a CSV or Excel file with your business data', done: false },
              { step: 3, text: 'Open Analytics to explore your data automatically', done: false },
              { step: 4, text: 'Run Forecasting, Sentiment, and Anomaly Detection', done: false },
              { step: 5, text: 'Ask questions in RAG Chatbot or run AI Agent analysis', done: false },
              { step: 6, text: 'Export a PDF or PowerPoint report with one click', done: false },
            ].map(({ step, text }) => (
              <div key={step} className="flex items-start gap-3">
                <div className="w-5 h-5 rounded-full bg-editorial-accent border border-editorial-primary/30 flex items-center justify-center text-xs text-editorial-primary font-black font-mono flex-shrink-0 mt-0.5 shadow-[1px_1px_0px_0px_#0B3D2E]">
                  {step}
                </div>
                <p className="text-sm text-editorial-text/80">{text}</p>
              </div>
            ))}
          </div>
          <button onClick={() => navigate('/settings')} className="btn-primary mt-5 w-full justify-center">
            <Zap size={15} /> Get Started — Add API Key
          </button>
        </div>
      </div>
    </div>
  )
}
