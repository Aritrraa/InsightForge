import React, { useEffect, useState, useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, Trash2, RefreshCw, CheckCircle, Clock, Eye, AlertCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { filesAPI, ragAPI } from '../utils/api'

export default function FilesPage() {
  const [files, setFiles] = useState([])
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [loading, setLoading] = useState(true)
  const [ingesting, setIngesting] = useState(null)

  const fetchFiles = async () => {
    try {
      const { data } = await filesAPI.list()
      setFiles(data)
    } catch {
      toast.error('Failed to load files')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchFiles() }, [])

  const onDrop = useCallback(async (accepted) => {
    if (!accepted.length) return
    setUploading(true)
    setUploadProgress(0)
    for (const file of accepted) {
      try {
        const { data } = await filesAPI.upload(file, setUploadProgress)
        toast.success(`${file.name} uploaded!`)
        setFiles(prev => [data, ...prev])
      } catch (err) {
        toast.error(err.response?.data?.detail || `Failed to upload ${file.name}`)
      }
    }
    setUploading(false)
    setUploadProgress(0)
    setTimeout(fetchFiles, 3000) // Refresh after preprocessing
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'application/pdf': ['.pdf'],
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    },
    multiple: true,
  })

  const handleDelete = async (id, name) => {
    if (!confirm(`Delete "${name}"?`)) return
    try {
      await filesAPI.delete(id)
      setFiles(prev => prev.filter(f => f.id !== id))
      toast.success('File deleted')
    } catch {
      toast.error('Delete failed')
    }
  }

  const handleIngest = async (id, name) => {
    setIngesting(id)
    try {
      const { data } = await ragAPI.ingest(id)
      toast.success(`${name} ingested into RAG — ${data.chunk_count} chunks`)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Ingestion failed')
    } finally {
      setIngesting(null)
    }
  }

  const formatSize = (bytes) => {
    if (!bytes) return '—'
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / 1024 / 1024).toFixed(1)} MB`
  }

  const TYPE_COLORS = { csv: 'badge-green', excel: 'badge-blue', pdf: 'badge-red', docx: 'badge-purple' }

  return (
    <div className="p-6 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-editorial-primary font-serif">Data Files</h1>
          <p className="text-sm text-editorial-text/70 mt-0.5">Upload CSV, Excel, PDF, or DOCX files</p>
        </div>
        <button onClick={fetchFiles} className="btn-secondary">
          <RefreshCw size={15} /> Refresh
        </button>
      </div>

      {/* Dropzone */}
      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-lg p-10 text-center cursor-pointer transition-all mb-6 ${
          isDragActive
            ? 'border-editorial-secondary bg-editorial-secondary/5 shadow-[3px_3px_0px_0px_#0B3D2E]'
            : 'border-editorial-primary/40 hover:border-editorial-primary hover:bg-editorial-accent/20'
        }`}
      >
        <input {...getInputProps()} />
        <Upload size={32} className={`mx-auto mb-3 ${isDragActive ? 'text-editorial-secondary' : 'text-editorial-primary/60'}`} />
        {uploading ? (
          <div>
            <p className="text-sm text-editorial-secondary font-bold font-mono">Uploading... {uploadProgress}%</p>
            <div className="mt-3 bg-editorial-accent/30 rounded-full h-1.5 max-w-xs mx-auto">
              <div className="bg-editorial-primary h-1.5 rounded-full transition-all" style={{ width: `${uploadProgress}%` }} />
            </div>
          </div>
        ) : isDragActive ? (
          <p className="text-sm text-editorial-secondary font-bold font-mono">Drop files here...</p>
        ) : (
          <>
            <p className="text-sm text-editorial-text font-bold">Drag & drop files here, or click to browse</p>
            <p className="text-xs text-editorial-text/60 mt-1 font-mono">Supports CSV, XLSX, XLS, PDF, DOCX — Max 200MB each</p>
          </>
        )}
      </div>

      {/* Files list */}
      {loading ? (
        <div className="flex items-center justify-center py-16">
          <div className="spinner w-8 h-8" />
        </div>
      ) : files.length === 0 ? (
        <div className="text-center py-16">
          <FileText size={40} className="text-editorial-primary/30 mx-auto mb-3" />
          <p className="text-editorial-text/60">No files yet. Upload your first dataset above.</p>
        </div>
      ) : (
        <div className="space-y-2">
          {files.map(f => (
            <div key={f.id} className="card flex items-center gap-4">
              {/* Icon */}
              <div className="w-10 h-10 rounded-lg bg-editorial-accent/30 border border-editorial-primary/20 flex items-center justify-center flex-shrink-0">
                <FileText size={18} className="text-editorial-primary" />
              </div>

              {/* Info */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="text-sm font-bold text-editorial-primary truncate">{f.original_name}</span>
                  <span className={TYPE_COLORS[f.file_type] || 'badge-blue'}>{f.file_type?.toUpperCase()}</span>
                  {f.is_processed
                    ? f.error
                      ? <span className="badge-red flex items-center gap-1 font-mono" title={f.error}><AlertCircle size={10} /> Error</span>
                      : <span className="badge-green flex items-center gap-1 font-mono"><CheckCircle size={10} /> Ready</span>
                    : <span className="badge-yellow flex items-center gap-1 font-mono"><Clock size={10} /> Processing</span>
                  }
                </div>
                <div className="text-xs text-editorial-text/70 mt-1 flex gap-3 flex-wrap font-mono">
                  {f.row_count && <span>{f.row_count.toLocaleString()} rows</span>}
                  {f.column_count && <span>{f.column_count} columns</span>}
                  {f.data_quality_score && <span>Quality: {f.data_quality_score}%</span>}
                  <span>{formatSize(f.file_size)}</span>
                </div>
                {f.columns && (
                  <div className="text-xs text-editorial-text/60 mt-1 truncate">
                    Columns: {f.columns.slice(0, 6).map(c => c.name).join(', ')}
                    {f.columns.length > 6 && ` +${f.columns.length - 6} more`}
                  </div>
                )}
              </div>

              {/* Actions */}
              <div className="flex items-center gap-2 flex-shrink-0">
                {f.is_processed && !f.error && (
                  <button
                    onClick={() => handleIngest(f.id, f.original_name)}
                    disabled={ingesting === f.id}
                    className="btn-secondary text-xs py-1.5 px-3"
                    title="Add to RAG chatbot"
                  >
                    {ingesting === f.id
                      ? <><div className="spinner w-3 h-3" /> Ingesting</>
                      : <><Eye size={13} /> Add to Chat</>
                    }
                  </button>
                )}
                <button
                  onClick={() => handleDelete(f.id, f.original_name)}
                  className="btn-danger text-xs py-1.5 px-3"
                >
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
