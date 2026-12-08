import React, { useEffect, useState } from 'react'
import { Shield, Play, Loader2, AlertTriangle, CheckCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { filesAPI, anomalyAPI } from '../utils/api'

export default function AnomalyPage() {
  const [files, setFiles] = useState([])
  const [form, setForm] = useState({ file_id: '', contamination: 0.05 })
  const [columns, setColumns] = useState([])
  const [selectedCols, setSelectedCols] = useState([])
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)

  useEffect(() => {
    filesAPI.list().then(({ data }) =>
      setFiles(data.filter(f => f.is_processed && !f.error && ['csv', 'excel'].includes(f.file_type)))
    )
  }, [])

  const handleFileChange = (id) => {
    const file = files.find(f => f.id === id)
    setForm(p => ({ ...p, file_id: id }))
    const numCols = file?.columns?.filter(c => ['int64', 'float64'].includes(c.dtype)) || []
    setColumns(numCols)
    setSelectedCols(numCols.map(c => c.name))
  }

  const toggleCol = (name) => setSelectedCols(prev =>
    prev.includes(name) ? prev.filter(c => c !== name) : [...prev, name]
  )

  const handleRun = async () => {
    if (!form.file_id) return toast.error('Select a file')
    setRunning(true); setResult(null)
    try {
      const { data } = await anomalyAPI.run({
        file_id: form.file_id,
        contamination: Number(form.contamination),
        feature_columns: selectedCols.length ? selectedCols : null,
      })
      setResult(data); toast.success(`Found ${data.anomaly_count} anomalies!`)
    } catch (err) { toast.error(err.response?.data?.detail || 'Failed') }
    finally { setRunning(false) }
  }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-editorial-primary font-serif">Anomaly Detection</h1>
        <p className="text-sm text-editorial-text/70 mt-0.5">Isolation Forest flags unusual patterns and potential fraud</p>
      </div>

      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Configure Detection</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Data File</label>
            <select className="select" value={form.file_id} onChange={e => handleFileChange(e.target.value)}>
              <option value="">— Select file —</option>
              {files.map(f => <option key={f.id} value={f.id}>{f.original_name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">
              Contamination Rate ({(form.contamination * 100).toFixed(0)}% expected anomalies)
            </label>
            <input type="range" min="0.01" max="0.20" step="0.01" value={form.contamination}
              onChange={e => setForm(p => ({ ...p, contamination: e.target.value }))}
              className="w-full accent-[#0B3D2E]" />
          </div>
        </div>

        {columns.length > 0 && (
          <div className="mb-4">
            <label className="block text-xs font-bold text-editorial-text/85 mb-2 font-mono uppercase">Feature Columns (select numeric cols to include)</label>
            <div className="flex flex-wrap gap-2">
              {columns.map(c => (
                <button
                  key={c.name}
                  onClick={() => toggleCol(c.name)}
                  className={`text-xs px-3 py-1.5 rounded-lg border transition-all font-mono font-bold ${
                    selectedCols.includes(c.name)
                      ? 'bg-editorial-primary/10 border-editorial-primary text-editorial-primary shadow-[1px_1px_0px_0px_#0B3D2E]'
                      : 'bg-editorial-accent/20 border-editorial-primary/20 text-editorial-text/60 hover:border-editorial-primary/50'
                  }`}
                >
                  {c.name}
                </button>
              ))}
            </div>
          </div>
        )}

        <button onClick={handleRun} disabled={running} className="btn-primary shadow-[2px_2px_0px_0px_#C75B12]">
          {running ? <><Loader2 size={15} className="animate-spin" /> Scanning...</> : <><Play size={15} /> Detect Anomalies</>}
        </button>
      </div>

      {result && (
        <div className="space-y-5">
          {/* Summary */}
          <div className="grid grid-cols-3 gap-4">
            <div className="stat-card">
              <div className="stat-label">Total Records</div>
              <div className="stat-value">{result.total_records.toLocaleString()}</div>
            </div>
            <div className={`stat-card ${result.anomaly_count > 0 ? 'border-editorial-secondary bg-editorial-secondary/5 shadow-[3px_3px_0px_0px_#C75B12]' : ''}`}>
              <div className="stat-label">Anomalies Found</div>
              <div className={`stat-value ${result.anomaly_count > 0 ? 'text-editorial-secondary font-black' : 'text-editorial-primary font-bold'}`}>
                {result.anomaly_count}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-label">Anomaly Rate</div>
              <div className="stat-value text-editorial-secondary font-black">{result.anomaly_pct}%</div>
            </div>
          </div>

          {/* Alert Banner */}
          {result.anomaly_count > 0 ? (
            <div className="card border-editorial-secondary/40 bg-editorial-secondary/5 flex items-start gap-3 shadow-[3px_3px_0px_0px_#C75B12]">
              <AlertTriangle size={18} className="text-editorial-secondary mt-0.5 flex-shrink-0" />
              <div>
                <div className="text-sm font-bold text-editorial-secondary font-mono uppercase">
                  {result.anomaly_count} anomalous records detected
                </div>
                <div className="text-xs text-editorial-text/80 mt-1">
                  These records deviate significantly from the normal data distribution.
                  Review them for potential fraud, data errors, or unusual business events.
                </div>
              </div>
            </div>
          ) : (
            <div className="card border-editorial-primary/30 bg-editorial-primary/5 flex items-center gap-3 shadow-[3px_3px_0px_0px_#0B3D2E]">
              <CheckCircle size={18} className="text-editorial-primary" />
              <span className="text-sm text-editorial-primary font-bold">No significant anomalies detected in your data.</span>
            </div>
          )}

          {/* Feature Variance */}
          {result.feature_importance?.length > 0 && (
            <div className="card">
              <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Feature Variance (higher = more spread)</h3>
              <div className="space-y-2">
                {result.feature_importance.slice(0, 8).map((f, i) => {
                  const max = result.feature_importance[0].std
                  const pct = max > 0 ? (f.std / max) * 100 : 0
                  return (
                    <div key={i} className="flex items-center gap-3 font-mono">
                      <span className="text-xs text-editorial-text font-bold w-32 truncate">{f.feature}</span>
                      <div className="flex-1 bg-editorial-accent/30 rounded-full h-1.5">
                        <div className="bg-editorial-primary h-1.5 rounded-full" style={{ width: `${pct}%` }} />
                      </div>
                      <span className="text-xs text-editorial-text/70 w-12 text-right">{f.std}</span>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {/* Anomaly Table */}
          {result.anomalies?.length > 0 && (
            <div className="card overflow-x-auto">
              <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Top Anomalous Records</h3>
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="border-b-2 border-editorial-primary">
                    <th className="text-left text-editorial-primary font-bold pb-2 pr-4">Row #</th>
                    <th className="text-left text-editorial-primary font-bold pb-2 pr-4">Score</th>
                    {result.feature_columns?.slice(0, 5).map(c => (
                      <th key={c} className="text-left text-editorial-primary font-bold pb-2 pr-4">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {result.anomalies.slice(0, 15).map((row, i) => (
                    <tr key={i} className="border-b border-editorial-primary/10 hover:bg-editorial-secondary/10">
                      <td className="py-2 pr-4 text-editorial-text/70">{row.row_index}</td>
                      <td className="py-2 pr-4 text-editorial-secondary font-bold">{row.anomaly_score}</td>
                      {result.feature_columns?.slice(0, 5).map(c => (
                        <td key={c} className="py-2 pr-4 text-editorial-text font-bold">{row[c] ?? '—'}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
