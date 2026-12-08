// ─── SentimentPage.jsx ────────────────────────────────────────────────────────
import React, { useEffect, useState } from 'react'
import { MessageSquare, Play, Loader2 } from 'lucide-react'
import { Doughnut } from 'react-chartjs-2'
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js'
import toast from 'react-hot-toast'
import { filesAPI, sentimentAPI } from '../utils/api'

ChartJS.register(ArcElement, Tooltip, Legend)

export default function SentimentPage() {
  const [files, setFiles] = useState([])
  const [form, setForm] = useState({ file_id: '', text_column: '', max_rows: 500 })
  const [columns, setColumns] = useState([])
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const [singleText, setSingleText] = useState('')
  const [singleResult, setSingleResult] = useState(null)

  useEffect(() => {
    filesAPI.list().then(({ data }) => {
      setFiles(data.filter(f => f.is_processed && !f.error && ['csv', 'excel'].includes(f.file_type)))
    })
  }, [])

  const handleFileChange = (id) => {
    const file = files.find(f => f.id === id)
    setForm(p => ({ ...p, file_id: id, text_column: '' }))
    setColumns(file?.columns?.filter(c => c.dtype === 'object') || [])
  }

  const handleRun = async () => {
    if (!form.file_id || !form.text_column) return toast.error('Select a file and text column')
    setRunning(true); setResult(null)
    try {
      const { data } = await sentimentAPI.run({ ...form, max_rows: Number(form.max_rows) })
      setResult(data); toast.success('Sentiment analysis complete!')
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed') }
    finally { setRunning(false) }
  }

  const handleSingleAnalyze = async () => {
    if (!singleText.trim()) return
    try {
      const { data } = await sentimentAPI.analyzeText(singleText)
      setSingleResult(data)
    } catch { toast.error('Analysis failed') }
  }

  const pieData = result ? {
    labels: ['Positive', 'Neutral', 'Negative'],
    datasets: [{
      data: [result.positive.count, result.neutral.count, result.negative.count],
      backgroundColor: ['rgba(16,185,129,0.8)', 'rgba(107,114,128,0.8)', 'rgba(239,68,68,0.8)'],
      borderWidth: 0,
    }]
  } : null

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-editorial-primary font-serif">Sentiment Analysis</h1>
        <p className="text-sm text-editorial-text/70 mt-0.5">DistilBERT-powered customer review classification</p>
      </div>

      {/* Quick Text Analyzer */}
      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Quick Text Analyzer</h2>
        <div className="flex gap-3">
          <input className="input flex-1" placeholder="Enter a review to analyze..." value={singleText}
            onChange={e => setSingleText(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && handleSingleAnalyze()} />
          <button onClick={handleSingleAnalyze} className="btn-primary flex-shrink-0 shadow-[2px_2px_0px_0px_#C75B12]">Analyze</button>
        </div>
        {singleResult && (
          <div className={`mt-3 flex items-center gap-3 p-3 rounded-lg ${
            singleResult.label === 'POSITIVE' ? 'bg-[#0B3D2E]/10 border border-[#0B3D2E]/30' : 'bg-[#C75B12]/10 border border-[#C75B12]/30'
          }`}>
            <span className={singleResult.label === 'POSITIVE' ? 'badge-green' : 'badge-red'}>{singleResult.label}</span>
            <span className="text-sm text-editorial-text font-bold">{(singleResult.score * 100).toFixed(1)}% confidence</span>
          </div>
        )}
      </div>

      {/* Bulk Analysis */}
      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Bulk File Analysis</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">File</label>
            <select className="select" value={form.file_id} onChange={e => handleFileChange(e.target.value)}>
              <option value="">— Select file —</option>
              {files.map(f => <option key={f.id} value={f.id}>{f.original_name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Text Column</label>
            <select className="select" value={form.text_column} onChange={e => setForm(p => ({ ...p, text_column: e.target.value }))}>
              <option value="">— Select column —</option>
              {columns.map(c => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Max Rows</label>
            <input type="number" className="input" value={form.max_rows} min={10} max={5000}
              onChange={e => setForm(p => ({ ...p, max_rows: e.target.value }))} />
          </div>
        </div>
        <button onClick={handleRun} disabled={running} className="btn-primary mt-4 shadow-[2px_2px_0px_0px_#C75B12]">
          {running ? <><Loader2 size={15} className="animate-spin" /> Analyzing...</> : <><Play size={15} /> Run Analysis</>}
        </button>
      </div>

      {result && (
        <div className="space-y-5">
          {/* Summary Stats */}
          <div className="grid grid-cols-4 gap-4">
            {[
              { label: 'Total Reviews', value: result.total_reviews, cls: 'text-editorial-text font-black font-serif' },
              { label: 'Positive', value: `${result.positive.pct}%`, cls: 'text-editorial-primary font-bold' },
              { label: 'Neutral', value: `${result.neutral.pct}%`, cls: 'text-editorial-text/60 font-medium' },
              { label: 'Negative', value: `${result.negative.pct}%`, cls: 'text-editorial-secondary font-bold' },
            ].map(s => (
              <div key={s.label} className="stat-card text-center">
                <div className="stat-label">{s.label}</div>
                <div className={`stat-value text-lg ${s.cls}`}>{s.value}</div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* Donut Chart */}
            <div className="card flex items-center justify-center">
              <div className="w-56 h-56">
                <Doughnut data={pieData} options={{
                  responsive: true, maintainAspectRatio: false, cutout: '65%',
                  plugins: { legend: { position: 'bottom', labels: { color: '#1F1F1F', font: { size: 11, family: 'Space Mono' } } } }
                }} />
              </div>
            </div>

            {/* Sample Results */}
            <div className="card overflow-y-auto max-h-64">
              <h3 className="text-xs font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Sample Predictions</h3>
              <div className="space-y-2">
                {result.sample_results?.slice(0, 10).map((r, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs py-1.5 border-b border-editorial-primary/15 last:border-0 font-mono">
                    <span className={r.label === 'POSITIVE' ? 'badge-green' : r.label === 'NEGATIVE' ? 'badge-red' : 'badge-yellow'}>
                      {r.label}
                    </span>
                    <span className="text-editorial-text font-bold flex-1">{r.text}</span>
                    <span className="text-editorial-text/60 flex-shrink-0">{(r.score * 100).toFixed(0)}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="card bg-editorial-accent/15 border-editorial-primary/30">
            <p className="text-xs text-editorial-text/80 font-mono">
              Model: <span className="text-editorial-secondary font-bold">{result.model}</span> •
              Analyzed <span className="text-editorial-primary font-black">{result.total_reviews}</span> reviews •
              Positive sentiment: <span className="text-editorial-primary font-black">{result.positive.pct}%</span>
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
