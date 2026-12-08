// ─── ReportsPage.jsx ──────────────────────────────────────────────────────────
import React, { useEffect, useState } from 'react'
import { FileText, Download, Loader2, Presentation } from 'lucide-react'
import toast from 'react-hot-toast'
import { reportsAPI, filesAPI } from '../utils/api'

export default function ReportsPage() {
  const [files, setFiles] = useState([])
  const [history, setHistory] = useState([])
  const [form, setForm] = useState({ title: '', file_id: '', agent_summary: '' })
  const [generatingPDF, setGeneratingPDF] = useState(false)
  const [generatingPPT, setGeneratingPPT] = useState(false)

  useEffect(() => {
    filesAPI.list().then(({ data }) => setFiles(data.filter(f => f.is_processed && !f.error)))
    reportsAPI.history().then(({ data }) => setHistory(data)).catch(() => {})
  }, [])

  const downloadBlob = (data, filename, type) => {
    const url = window.URL.createObjectURL(new Blob([data], { type }))
    const a = document.createElement('a'); a.href = url; a.download = filename; a.click()
    window.URL.revokeObjectURL(url)
  }

  const handlePDF = async () => {
    if (!form.title) return toast.error('Enter a report title')
    setGeneratingPDF(true)
    try {
      const { data } = await reportsAPI.pdf({
        title: form.title, file_id: form.file_id || null,
        agent_summary: form.agent_summary || null,
        include_sections: ['summary', 'analytics', 'recommendations'],
      })
      downloadBlob(data, `${form.title}.pdf`, 'application/pdf')
      toast.success('PDF downloaded!')
      reportsAPI.history().then(({ data }) => setHistory(data))
    } catch { toast.error('PDF generation failed') }
    finally { setGeneratingPDF(false) }
  }

  const handlePPT = async () => {
    if (!form.title) return toast.error('Enter a report title')
    setGeneratingPPT(true)
    try {
      const { data } = await reportsAPI.pptx({
        title: form.title, file_id: form.file_id || null,
        agent_summary: form.agent_summary || null,
      })
      downloadBlob(data, `${form.title}.pptx`,
        'application/vnd.openxmlformats-officedocument.presentationml.presentation')
      toast.success('PowerPoint downloaded!')
      reportsAPI.history().then(({ data }) => setHistory(data))
    } catch { toast.error('PPTX generation failed') }
    finally { setGeneratingPPT(false) }
  }

  return (
    <div className="p-6 max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-editorial-primary font-serif">Report Generator</h1>
        <p className="text-sm text-editorial-text/70 mt-0.5">Auto-generate PDF business reports and PowerPoint presentations</p>
      </div>

      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Generate Report</h2>
        <div className="space-y-4">
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Report Title *</label>
            <input className="input" placeholder="Q2 Business Performance Analysis"
              value={form.title} onChange={e => setForm(p => ({ ...p, title: e.target.value }))} />
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Data File (optional)</label>
            <select className="select" value={form.file_id} onChange={e => setForm(p => ({ ...p, file_id: e.target.value }))}>
              <option value="">— No file selected —</option>
              {files.map(f => <option key={f.id} value={f.id}>{f.original_name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">AI Insights (paste from Agents page, optional)</label>
            <textarea className="input resize-none" rows={4}
              placeholder="Paste the CEO Agent executive summary here to include AI insights in the report..."
              value={form.agent_summary} onChange={e => setForm(p => ({ ...p, agent_summary: e.target.value }))} />
          </div>
          <div className="flex gap-3 flex-wrap">
            <button onClick={handlePDF} disabled={generatingPDF || generatingPPT} className="btn-primary shadow-[2px_2px_0px_0px_#C75B12]">
              {generatingPDF ? <><Loader2 size={15} className="animate-spin" /> Generating PDF...</> : <><FileText size={15} /> Download PDF</>}
            </button>
            <button onClick={handlePPT} disabled={generatingPDF || generatingPPT} className="btn-secondary">
              {generatingPPT ? <><Loader2 size={15} className="animate-spin" /> Generating PPTX...</> : <><FileText size={15} /> Download PowerPoint</>}
            </button>
          </div>
        </div>
      </div>

      {history.length > 0 && (
        <div className="card">
          <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Report History</h3>
          <div className="space-y-2">
            {history.map(r => (
              <div key={r.id} className="flex items-center gap-3 py-2 border-b border-editorial-primary/10 last:border-0 font-mono">
                <FileText size={15} className="text-editorial-primary/60 flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-editorial-text font-bold truncate">{r.title}</div>
                  <div className="text-xs text-editorial-text/50">{new Date(r.created_at).toLocaleString()}</div>
                </div>
                <span className={r.report_type === 'pdf' ? 'badge-red' : 'badge-blue'}>{r.report_type?.toUpperCase()}</span>
                <button onClick={async () => {
                  const { data } = await reportsAPI.download(r.id)
                  const type = r.report_type === 'pdf' ? 'application/pdf' :
                    'application/vnd.openxmlformats-officedocument.presentationml.presentation'
                  downloadBlob(data, `${r.title}.${r.report_type}`, type)
                }} className="text-editorial-primary hover:text-editorial-secondary transition-colors">
                  <Download size={15} />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
