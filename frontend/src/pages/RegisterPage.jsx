import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Zap, Eye, EyeOff, Loader2, ArrowLeft } from 'lucide-react'
import toast from 'react-hot-toast'
import { authAPI } from '../utils/api'
import { useAuthStore } from '../store'

export default function RegisterPage() {
  const [form, setForm] = useState({ name: '', email: '', password: '', confirm: '' })
  const [showPwd, setShowPwd] = useState(false)
  const [loading, setLoading] = useState(false)
  const { login } = useAuthStore()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!form.name || !form.email || !form.password) return toast.error('Please fill all fields')
    if (form.password !== form.confirm) return toast.error('Passwords do not match')
    if (form.password.length < 8) return toast.error('Password must be at least 8 characters')
    setLoading(true)
    try {
      const { data } = await authAPI.register({ name: form.name.trim(), email: form.email.trim(), password: form.password })
      login(data.access_token, data.user)
      toast.success(`Welcome to InsightForge AI, ${data.user.name}!`)
      navigate('/dashboard')
    } catch (err) {
      const msg = err.response?.data?.error?.message || err.response?.data?.detail || err.message || 'Registration failed'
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
          <h2 className="text-xl font-black text-[#0B3D2E] mb-6 font-serif border-b-2 border-[#0B3D2E] pb-2">CREATE AN ACCOUNT</h2>
          
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Full Name</label>
              <input 
                className="input" 
                placeholder="Aritra Das" 
                value={form.name}
                onChange={e => setForm(p => ({ ...p, name: e.target.value }))} 
                autoFocus 
              />
            </div>
            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Email Address</label>
              <input 
                type="email" 
                className="input" 
                placeholder="you@domain.com" 
                value={form.email}
                onChange={e => setForm(p => ({ ...p, email: e.target.value }))} 
              />
            </div>
            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Access Code / Password</label>
              <div className="relative">
                <input 
                  type={showPwd ? 'text' : 'password'} 
                  className="input pr-10"
                  placeholder="Min 6 characters" 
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
            <div>
              <label className="block text-xs font-mono font-bold text-[#1F1F1F]/70 uppercase tracking-wider mb-1.5">Confirm Password</label>
              <input 
                type="password" 
                className="input" 
                placeholder="••••••••" 
                value={form.confirm}
                onChange={e => setForm(p => ({ ...p, confirm: e.target.value }))} 
              />
            </div>
            
            <button type="submit" disabled={loading} className="btn-primary w-full justify-center py-2.5 mt-4">
              {loading && <Loader2 size={16} className="animate-spin" />}
              {loading ? 'CREATING LEDGER...' : 'REGISTER RESEARCHER'}
            </button>
          </form>
          
          <p className="text-center text-xs font-mono font-bold text-[#1F1F1F]/60 mt-6 pt-4 border-t border-[#0B3D2E]/20">
            REGISTERED ALREADY?{' '}
            <Link to="/login" className="text-[#C75B12] hover:text-[#0B3D2E] underline">SIGN IN HERE</Link>
          </p>
        </div>
      </div>
    </div>
  )
}
