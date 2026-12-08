import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Zap, Eye, EyeOff, Loader2, ArrowLeft } from 'lucide-react'
import toast from 'react-hot-toast'
import { authAPI } from '../utils/api'
import { useAuthStore } from '../store'

export default function LoginPage() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [showPwd, setShowPwd] = useState(false)
  const [loading, setLoading] = useState(false)
  const { login } = useAuthStore()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.email || !form.password) return toast.error('Please fill all fields')
    setLoading(true)
    try {
      const { data } = await authAPI.login(form.email, form.password)
      login(data.access_token, data.user)
      toast.success(`Welcome back, ${data.user.name}!`)
      navigate('/dashboard')
    } catch (err) {
      const msg = err.response?.data?.error?.message || err.response?.data?.detail || err.message || 'Login failed'
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F7F4ED] flex items-center justify-center p-4 relative selection:bg-[#C75B12] selection:text-[#F7F4ED] editorial-grid">
      
      {/* Return to Home link */}
      <div className="absolute top-4 left-4">
        <Link to="/" className="inline-flex items-center gap-2 text-xs font-mono font-bold text-[#0B3D2E] hover:text-[#C75B12] transition-colors">
          <ArrowLeft size={14} /> BACK TO ARCHIVE
        </Link>
      </div>

      <div className="w-full max-w-sm relative">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-12 h-12 bg-[#0B3D2E] border-2 border-[#0B3D2E] mb-4 shadow-[3px_3px_0px_0px_#C75B12]">
            <Zap size={20} className="text-[#F7F4ED]" />
          </div>
          <h1 className="text-3xl font-black text-[#0B3D2E] font-serif tracking-tight">InsightForge</h1>
          <p className="text-xs font-mono font-bold text-[#C75B12] mt-1 tracking-widest uppercase">COGNITIVE BI PLATFORM</p>
        </div>

        <div className="card bg-[#FAF8F5]">
          <h2 className="text-xl font-black text-[#0B3D2E] mb-6 font-serif border-b-2 border-[#0B3D2E] pb-2">SIGN IN TO CONSOLE</h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Email Address</label>
              <input
                type="email"
                className="input"
                placeholder="you@domain.com"
                value={form.email}
                onChange={e => setForm(p => ({ ...p, email: e.target.value }))}
                autoFocus
              />
            </div>

            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Secret Key / Password</label>
              <div className="relative">
                <input
                  type={showPwd ? 'text' : 'password'}
                  className="input pr-10"
                  placeholder="••••••••"
                  value={form.password}
                  onChange={e => setForm(p => ({ ...p, password: e.target.value }))}
                />
                <button
                  type="button"
                  onClick={() => setShowPwd(p => !p)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#0B3D2E] hover:text-[#C75B12]"
                >
                  {showPwd ? <EyeOff size={15} /> : <Eye size={15} />}
                </button>
              </div>
            </div>

            <button type="submit" disabled={loading} className="btn-primary w-full justify-center py-2.5 mt-4">
              {loading ? <Loader2 size={16} className="animate-spin" /> : null}
              {loading ? 'AUTHENTICATING...' : 'ACCESS CONSOLE'}
            </button>
          </form>

          <p className="text-center text-xs font-mono font-bold text-[#1F1F1F]/60 mt-6 pt-4 border-t border-[#0B3D2E]/20">
            NEW RESEARCHER?{' '}
            <Link to="/register" className="text-[#C75B12] hover:text-[#0B3D2E] underline">REGISTER HERE</Link>
          </p>
        </div>

        {/* Demo hint */}
        <p className="text-center text-[10px] font-mono font-bold text-[#1F1F1F]/40 mt-4 uppercase">
          // Demo Mode: register any email address to begin
        </p>
      </div>
    </div>
  )
}
