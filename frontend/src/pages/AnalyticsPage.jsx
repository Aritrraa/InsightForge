import React, { useEffect, useState } from 'react'
import { BarChart3, TrendingUp, RefreshCw, ChevronDown } from 'lucide-react'
import { Bar, Line, Doughnut } from 'react-chartjs-2'
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, LineElement,
  PointElement, ArcElement, Title, Tooltip, Legend, Filler
} from 'chart.js'
import toast from 'react-hot-toast'
import { filesAPI, analyticsAPI } from '../utils/api'

ChartJS.register(CategoryScale, LinearScale, BarElement, LineElement, PointElement, ArcElement, Title, Tooltip, Legend, Filler)

const CHART_DEFAULTS = {
  plugins: { legend: { labels: { color: '#1F1F1F', font: { size: 11, family: 'Space Mono' } } } },
  scales: {
    x: { ticks: { color: '#1F1F1F', font: { size: 10, family: 'Space Mono' } }, grid: { color: 'rgba(11, 61, 46, 0.1)' } },
    y: { ticks: { color: '#1F1F1F', font: { size: 10, family: 'Space Mono' } }, grid: { color: 'rgba(11, 61, 46, 0.1)' } },
  },
  responsive: true,
  maintainAspectRatio: false,
}

export default function AnalyticsPage() {
  const [files, setFiles] = useState([])
  const [selectedFile, setSelectedFile] = useState('')
  const [dashboard, setDashboard] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    filesAPI.list().then(({ data }) => {
      const processed = data.filter(f => f.is_processed && !f.error && ['csv', 'excel'].includes(f.file_type))
      setFiles(processed)
      if (processed.length > 0) setSelectedFile(processed[0].id)
    }).catch(() => toast.error('Failed to load files'))
  }, [])

  useEffect(() => {
    if (!selectedFile) return
    setLoading(true)
    setDashboard(null)
    analyticsAPI.dashboard(selectedFile)
      .then(({ data }) => setDashboard(data))
      .catch(() => toast.error('Failed to load analytics'))
      .finally(() => setLoading(false))
  }, [selectedFile])

  const formatValue = (v, format) => {
    if (typeof v !== 'number') return v
    if (format === 'currency') return `₹${v.toLocaleString('en-IN', { maximumFractionDigits: 0 })}`
    return v.toLocaleString()
  }

  return (
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
        <div>
          <h1 className="text-xl font-bold text-editorial-primary font-serif">Analytics Dashboard</h1>
          <p className="text-sm text-editorial-text/75 mt-0.5">Auto-generated insights from your data</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="relative">
            <select
              className="select pr-8 appearance-none bg-[#FAF8F5] border-[#0B3D2E] text-editorial-text"
              value={selectedFile}
              onChange={e => setSelectedFile(e.target.value)}
            >
              <option value="">— Select a file —</option>
              {files.map(f => <option key={f.id} value={f.id}>{f.original_name}</option>)}
            </select>
            <ChevronDown size={14} className="absolute right-2 top-1/2 -translate-y-1/2 text-editorial-primary pointer-events-none" />
          </div>
          <button onClick={() => setSelectedFile(s => s)} className="btn-secondary">
            <RefreshCw size={15} />
          </button>
        </div>
      </div>

      {!selectedFile && (
        <div className="text-center py-20">
          <BarChart3 size={48} className="text-editorial-primary/30 mx-auto mb-4" />
          <p className="text-editorial-text/60">Select a processed CSV or Excel file to view analytics</p>
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center py-20">
          <div className="spinner w-10 h-10" />
        </div>
      )}

      {dashboard && !loading && (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {dashboard.kpis?.map((kpi, i) => (
              <div key={i} className="stat-card">
                <div className="stat-label">{kpi.label}</div>
                <div className="stat-value">{formatValue(kpi.value, kpi.format)}</div>
                {kpi.mean !== undefined && (
                  <div className="text-xs text-editorial-text/60 font-mono">Avg: {formatValue(kpi.mean, kpi.format)}</div>
                )}
              </div>
            ))}
          </div>

          {/* Data Quality */}
          {dashboard.data_quality_score && (
            <div className="card">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider">Data Quality Score</h3>
                <span className={`badge text-sm font-bold ${dashboard.data_quality_score >= 80 ? 'badge-green' : dashboard.data_quality_score >= 60 ? 'badge-yellow' : 'badge-red'}`}>
                  {dashboard.data_quality_score}%
                </span>
              </div>
              <div className="bg-editorial-accent/30 rounded-full h-2">
                <div
                  className={`h-2 rounded-full transition-all ${dashboard.data_quality_score >= 80 ? 'bg-editorial-primary' : dashboard.data_quality_score >= 60 ? 'bg-editorial-secondary' : 'bg-red-500'}`}
                  style={{ width: `${dashboard.data_quality_score}%` }}
                />
              </div>
              <div className="flex gap-6 mt-3 text-xs text-editorial-text/70 font-mono">
                <span>{dashboard.row_count?.toLocaleString()} rows</span>
                <span>{dashboard.column_count} columns</span>
                <span className="text-editorial-secondary font-bold">{dashboard.columns?.numeric?.length || 0} numeric cols</span>
                <span className="text-editorial-primary font-bold">{dashboard.columns?.categorical?.length || 0} categorical cols</span>
              </div>
            </div>
          )}

          {/* Trend Chart */}
          {dashboard.trend_chart && (
            <div className="card">
              <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">{dashboard.trend_chart.title}</h3>
              <div className="h-64">
                <Line
                  data={{
                    labels: dashboard.trend_chart.x,
                    datasets: [{
                      label: dashboard.trend_chart.y_label,
                      data: dashboard.trend_chart.y,
                      borderColor: '#0B3D2E',
                      backgroundColor: 'rgba(11, 61, 46, 0.05)',
                      fill: true,
                      tension: 0.4,
                      pointRadius: 2,
                      borderWidth: 2,
                    }],
                  }}
                  options={{ ...CHART_DEFAULTS, plugins: { ...CHART_DEFAULTS.plugins, legend: { display: false } } }}
                />
              </div>
            </div>
          )}

          {/* Distribution Charts */}
          {dashboard.distributions?.length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-editorial-primary font-serif mb-3">Numeric Distributions</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {dashboard.distributions.map((dist, i) => (
                  <div key={i} className="card">
                    <h4 className="text-xs font-bold text-editorial-secondary font-mono uppercase tracking-wider mb-3">{dist.column}</h4>
                    <div className="h-44">
                      <Bar
                        data={{
                          labels: dist.bins.map(b => b.toFixed(1)),
                          datasets: [{
                            label: 'Count',
                            data: dist.counts,
                            backgroundColor: 'rgba(199, 91, 18, 0.7)',
                            borderColor: '#C75B12',
                            borderWidth: 1.5,
                          }],
                        }}
                        options={{ ...CHART_DEFAULTS, plugins: { legend: { display: false } } }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Categorical Charts */}
          {dashboard.categorical_charts?.length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-editorial-primary font-serif mb-3">Categorical Breakdown</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                {dashboard.categorical_charts.map((chart, i) => (
                  <div key={i} className="card">
                    <h4 className="text-xs font-bold text-editorial-secondary font-mono uppercase tracking-wider mb-3">{chart.column}</h4>
                    <div className="h-52">
                      <Doughnut
                        data={{
                          labels: chart.labels,
                          datasets: [{
                            data: chart.values,
                            backgroundColor: [
                              '#0B3D2E','#C75B12','#E6D5B8','#1F1F1F','#84cc16',
                              '#ef4444','#ec4899','#f97316','#3b82f6','#8b5cf6'
                            ],
                            borderWidth: 1.5,
                            borderColor: '#FAF8F5',
                          }],
                        }}
                        options={{
                          responsive: true, maintainAspectRatio: false,
                          plugins: { legend: { position: 'bottom', labels: { color: '#1F1F1F', font: { size: 10, family: 'Space Mono' }, padding: 8 } } },
                        }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Column Summary Table */}
          <div className="card overflow-x-auto">
            <h3 className="text-sm font-bold text-editorial-primary font-mono uppercase tracking-wider mb-4">Column Summary</h3>
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b-2 border-editorial-primary">
                  {['Column', 'Type', 'Unique', 'Nulls', 'Min', 'Max', 'Mean'].map(h => (
                    <th key={h} className="text-left text-editorial-primary font-bold font-mono pb-2 pr-4">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {dashboard.kpis && files.find(f => f.id === selectedFile)?.columns?.map((col, i) => (
                  <tr key={i} className="border-b border-editorial-primary/10 hover:bg-editorial-accent/20">
                    <td className="py-2 pr-4 text-editorial-text font-bold font-mono">{col.name}</td>
                    <td className="py-2 pr-4"><span className="badge-blue">{col.dtype}</span></td>
                    <td className="py-2 pr-4 text-editorial-text/80 font-mono">{col.unique_count?.toLocaleString()}</td>
                    <td className="py-2 pr-4 text-editorial-text/80 font-mono">{col.null_count}</td>
                    <td className="py-2 pr-4 text-editorial-text/70 font-mono">{col.min?.toFixed(2) ?? '—'}</td>
                    <td className="py-2 pr-4 text-editorial-text/70 font-mono">{col.max?.toFixed(2) ?? '—'}</td>
                    <td className="py-2 pr-4 text-editorial-text/70 font-mono">{col.mean?.toFixed(2) ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
