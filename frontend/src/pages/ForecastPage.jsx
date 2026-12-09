import React, { useEffect, useState } from 'react'
import { TrendingUp, Play, ChevronDown, Loader2, AlertTriangle } from 'lucide-react'
import { Line } from 'react-chartjs-2'
import { Chart as ChartJS, CategoryScale, LinearScale, LineElement, PointElement, Title, Tooltip, Legend, Filler } from 'chart.js'
import toast from 'react-hot-toast'
import { filesAPI, forecastAPI } from '../utils/api'

ChartJS.register(CategoryScale, LinearScale, LineElement, PointElement, Title, Tooltip, Legend, Filler)

export default function ForecastPage() {
  const [files, setFiles] = useState([])
  const [form, setForm] = useState({ file_id: '', date_column: '', target_column: '', periods: 30, model: 'xgboost' })
  const [columns, setColumns] = useState([])
  const [result, setResult] = useState(null)
  const [running, setRunning] = useState(false)
  const [history, setHistory] = useState([])

  useEffect(() => {
    filesAPI.list().then(({ data }) => {
      const ok = data.filter(f => f.is_processed && !f.error && ['csv', 'excel'].includes(f.file_type))
      setFiles(ok)
    })
    forecastAPI.history().then(({ data }) => setHistory(data)).catch(() => {})
  }, [])

  const handleFileChange = (fileId) => {
    setForm(p => ({ ...p, file_id: fileId, date_column: '', target_column: '' }))
    const file = files.find(f => f.id === fileId)
    if (file?.columns) setColumns(file.columns)
    else setColumns([])
  }

  const handleRun = async () => {
    if (!form.file_id || !form.date_column || !form.target_column)
      return toast.error('Please select file, date column, and target column')
    setRunning(true)
    setResult(null)
    try {
      const { data } = await forecastAPI.run({ ...form, periods: Number(form.periods) })
      setResult(data)
      toast.success('Forecast complete!')
      forecastAPI.history().then(({ data }) => setHistory(data))
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Forecast failed')
    } finally {
      setRunning(false)
    }
  }

  const numericCols = columns.filter(c => ['int64', 'float64'].includes(c.dtype))
  const allCols = columns

  const chartData = result ? {
    labels: [
      ...result.forecast_data.historical.slice(-30).map(d => d.ds),
      ...result.forecast_data.forecast.map(d => d.ds)
    ],
    datasets: [
      {
        label: 'Historical',
        data: [
          ...result.forecast_data.historical.slice(-30).map(d => d.y),
          ...result.forecast_data.forecast.map(() => null)
        ],
        borderColor: '#3b82f6', backgroundColor: 'rgba(59,130,246,0.08)',
        fill: true, tension: 0.4, pointRadius: 1, borderWidth: 2,
      },
      {
        label: 'Forecast',
        data: [
          ...result.forecast_data.historical.slice(-30).map(() => null),
          ...result.forecast_data.forecast.map(d => d.yhat)
        ],
        borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.08)',
        fill: true, tension: 0.4, pointRadius: 1, borderWidth: 2, borderDash: [4, 4],
      },
      {
        label: 'Upper Bound',
        data: [
          ...result.forecast_data.historical.slice(-30).map(() => null),
          ...result.forecast_data.forecast.map(d => d.yhat_upper)
        ],
        borderColor: 'rgba(16,185,129,0.3)', backgroundColor: 'rgba(16,185,129,0.04)',
        fill: '+1', tension: 0.4, pointRadius: 0, borderWidth: 1,
      },
      {
        label: 'Lower Bound',
        data: [
          ...result.forecast_data.historical.slice(-30).map(() => null),
          ...result.forecast_data.forecast.map(d => d.yhat_lower)
        ],
        borderColor: 'rgba(16,185,129,0.3)', fill: false,
        tension: 0.4, pointRadius: 0, borderWidth: 1,
      },
    ],
  } : null

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl font-bold text-editorial-primary font-serif">Revenue Forecasting</h1>
        <p className="text-sm text-editorial-text/70 mt-0.5">Predict future sales using XGBoost regression</p>
      </div>

      {/* Config Panel */}
      <div className="card mb-6">
        <h2 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Configure Forecast</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Data File</label>
            <select className="select" value={form.file_id} onChange={e => handleFileChange(e.target.value)}>
              <option value="">— Select file —</option>
              {files.map(f => <option key={f.id} value={f.id}>{f.original_name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Date Column</label>
            <select className="select" value={form.date_column} onChange={e => setForm(p => ({ ...p, date_column: e.target.value }))}>
              <option value="">— Select column —</option>
              {allCols.map(c => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Target (Revenue) Column</label>
            <select className="select" value={form.target_column} onChange={e => setForm(p => ({ ...p, target_column: e.target.value }))}>
              <option value="">— Select column —</option>
              {numericCols.map(c => <option key={c.name} value={c.name}>{c.name}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Forecast Periods (days)</label>
            <input type="number" className="input" value={form.periods} min={7} max={365}
              onChange={e => setForm(p => ({ ...p, periods: e.target.value }))} />
          </div>
          <div>
            <label className="block text-xs font-bold text-editorial-text/80 mb-1.5 font-mono uppercase">Model</label>
            <select className="select" value={form.model} onChange={e => setForm(p => ({ ...p, model: e.target.value }))}>
              <option value="xgboost">XGBoost Regressor (implemented)</option>
              <option value="prophet">Prophet preset (uses XGBoost fallback)</option>
            </select>
          </div>
          <div className="flex items-end">
            <button onClick={handleRun} disabled={running} className="btn-primary w-full justify-center py-2.5 shadow-[2px_2px_0px_0px_#C75B12]">
              {running ? <><Loader2 size={15} className="animate-spin" /> Running...</> : <><Play size={15} /> Run Forecast</>}
            </button>
          </div>
        </div>
      </div>

      {/* Result */}
      {result && (
        <div className="space-y-5">
          {/* Metrics */}
          <div className="grid grid-cols-3 gap-4">
            {Object.entries(result.metrics).map(([k, v]) => (
              <div key={k} className="stat-card text-center">
                <div className="stat-label">{k}</div>
                <div className="stat-value text-lg">{v.toLocaleString()}</div>
              </div>
            ))}
          </div>

          {/* Next period highlight */}
          {result.forecast_data.forecast?.length > 0 && (
            <div className="card border-editorial-primary/30 bg-editorial-accent/25 shadow-[3px_3px_0px_0px_#0B3D2E]">
              <div className="flex items-center gap-3">
                <TrendingUp size={20} className="text-editorial-primary" />
                <div>
                  <div className="text-xs font-bold text-editorial-primary/70 font-mono uppercase">Next Period Forecast ({result.forecast_data.forecast[0].ds})</div>
                  <div className="text-2xl font-black text-editorial-primary">
                    {result.forecast_data.forecast[0].yhat.toLocaleString()}
                  </div>
                  <div className="text-xs text-editorial-text/70 font-mono">
                    Range: {result.forecast_data.forecast[0].yhat_lower.toLocaleString()} — {result.forecast_data.forecast[0].yhat_upper.toLocaleString()}
                  </div>
                </div>
                <div className="ml-auto badge-green capitalize">{result.model}</div>
              </div>
            </div>
          )}

          {/* Chart */}
          <div className="card">
            <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Forecast Chart</h3>
            <div className="h-72">
              <Line data={chartData} options={{
                responsive: true, maintainAspectRatio: false,
                plugins: { legend: { labels: { color: '#1F1F1F', font: { size: 10, family: 'Space Mono' } } } },
                scales: {
                  x: { ticks: { color: '#1F1F1F', font: { size: 9, family: 'Space Mono' }, maxTicksLimit: 12 }, grid: { color: 'rgba(11, 61, 46, 0.1)' } },
                  y: { ticks: { color: '#1F1F1F', font: { size: 10, family: 'Space Mono' } }, grid: { color: 'rgba(11, 61, 46, 0.1)' } },
                },
              }} />
            </div>
          </div>

          {/* Forecast Table */}
          <div className="card overflow-x-auto">
            <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Forecast Values</h3>
            <table className="w-full text-xs font-mono">
              <thead>
                <tr className="border-b-2 border-editorial-primary">
                  {['Date', 'Forecast', 'Lower Bound', 'Upper Bound'].map(h => (
                    <th key={h} className="text-left text-editorial-primary font-bold pb-2 pr-4">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.forecast_data.forecast.slice(0, 15).map((row, i) => (
                  <tr key={i} className="border-b border-editorial-primary/10 hover:bg-editorial-accent/20">
                    <td className="py-2 pr-4 text-editorial-text font-bold">{row.ds}</td>
                    <td className="py-2 pr-4 text-editorial-primary font-bold">{row.yhat.toLocaleString()}</td>
                    <td className="py-2 pr-4 text-editorial-text/70">{row.yhat_lower.toLocaleString()}</td>
                    <td className="py-2 pr-4 text-editorial-text/70">{row.yhat_upper.toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="card mt-6">
          <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-3">Recent Forecasts</h3>
          <div className="space-y-2">
            {history.slice(0, 5).map(h => (
              <div key={h.id} className="flex items-center gap-3 text-sm py-1.5 border-b border-editorial-primary/10 last:border-0 font-mono">
                <span className="badge-blue capitalize">{h.model_used}</span>
                <span className="text-editorial-text font-bold">{h.target_column}</span>
                <span className="text-editorial-text/50 text-xs">vs</span>
                <span className="text-editorial-text/80">{h.date_column}</span>
                <span className="ml-auto text-xs text-editorial-text/50">{new Date(h.created_at).toLocaleDateString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
