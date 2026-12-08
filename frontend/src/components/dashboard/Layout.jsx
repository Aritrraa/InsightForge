import React from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Files, BarChart3, TrendingUp, MessageSquare,
  AlertTriangle, Bot, FileText, Settings, LogOut, Zap, ChevronLeft,
  Brain, Shield, FolderSearch
} from 'lucide-react'
import { useAuthStore, useAppStore } from '../../store'
import clsx from 'clsx'

const NAV_ITEMS = [
  { path: '/investigations', label: 'Workspace',      icon: FolderSearch },
  { path: '/dashboard',  label: 'Dashboard',         icon: LayoutDashboard },
  { path: '/files',      label: 'Data Files',         icon: Files },
  { path: '/analytics',  label: 'Analytics',          icon: BarChart3 },
  { path: '/forecast',   label: 'Forecasting',        icon: TrendingUp },
  { path: '/sentiment',  label: 'Sentiment',          icon: MessageSquare },
  { path: '/anomaly',    label: 'Anomaly Detection',  icon: Shield },
  { path: '/chat',       label: 'RAG Chatbot',        icon: Bot },
  { path: '/agents',     label: 'AI Agents',          icon: Brain },
  { path: '/reports',    label: 'Reports',            icon: FileText },
  { path: '/settings',   label: 'Settings',           icon: Settings },
]

export default function Layout() {
  const { user, logout } = useAuthStore()
  const { sidebarOpen, toggleSidebar } = useAppStore()
  const navigate = useNavigate()

  return (
    <div className="flex h-screen bg-[#F7F4ED] overflow-hidden selection:bg-[#C75B12] selection:text-[#F7F4ED]">
      {/* Sidebar */}
      <aside className={clsx(
        'flex flex-col bg-[#FAF8F5] border-r-2 border-[#0B3D2E] transition-all duration-300 flex-shrink-0',
        sidebarOpen ? 'w-60' : 'w-16'
      )}>
        {/* Logo */}
        <div className="flex items-center gap-3 px-4 py-4 border-b-2 border-[#0B3D2E]">
          <div className="w-8 h-8 bg-[#0B3D2E] border-2 border-[#0B3D2E] flex items-center justify-center flex-shrink-0 shadow-[2px_2px_0px_0px_#C75B12]">
            <Zap size={14} className="text-[#F7F4ED]" />
          </div>
          {sidebarOpen && (
            <div className="min-w-0">
              <div className="text-sm font-black text-[#0B3D2E] leading-none font-serif tracking-tight">InsightForge</div>
              <div className="text-[10px] font-mono font-bold text-[#C75B12] mt-0.5 tracking-widest uppercase">COGNITIVE BI</div>
            </div>
          )}
          <button
            onClick={toggleSidebar}
            className="ml-auto p-1 border border-[#0B3D2E] bg-[#F7F4ED] text-[#0B3D2E] hover:bg-[#E6D5B8] transition-colors flex-shrink-0"
          >
            <ChevronLeft size={14} className={clsx('transition-transform', !sidebarOpen && 'rotate-180')} />
          </button>
        </div>

        {/* Nav */}
        <nav className="flex-1 p-2 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map(({ path, label, icon: Icon }) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                clsx('sidebar-link', isActive && 'active', !sidebarOpen && 'justify-center px-0')
              }
              title={!sidebarOpen ? label : undefined}
            >
              <Icon size={16} className="flex-shrink-0" />
              {sidebarOpen && <span className="truncate">{label}</span>}
            </NavLink>
          ))}
        </nav>

        {/* Global Report CTA */}
        <div className="p-2 border-t-2 border-[#0B3D2E]">
          {sidebarOpen ? (
            <button
              onClick={() => navigate('/reports')}
              className="btn-primary w-full justify-center text-xs py-2 shadow-[2px_2px_0px_0px_#C75B12]"
            >
              <FileText size={14} /> Generate Report
            </button>
          ) : (
            <button
              onClick={() => navigate('/reports')}
              className="sidebar-link justify-center w-full"
              title="Generate Report"
            >
              <FileText size={16} className="text-[#C75B12]" />
            </button>
          )}
        </div>

        {/* User Card */}
        <div className="p-2 border-t-2 border-[#0B3D2E] bg-[#E6D5B8]/20">
          <div className={clsx(
            'flex items-center gap-3 px-3 py-2 border border-transparent rounded-[4px]',
            !sidebarOpen && 'justify-center px-0'
          )}>
            <div className="w-7 h-7 bg-[#C75B12] text-[#F7F4ED] border border-[#0B3D2E] flex items-center justify-center text-xs font-black flex-shrink-0">
              {user?.name?.[0]?.toUpperCase() || 'U'}
            </div>
            {sidebarOpen && (
              <div className="flex-1 min-w-0">
                <div className="text-xs font-black text-[#1F1F1F] truncate">{user?.name}</div>
                <div className="text-[10px] font-mono text-[#1F1F1F]/60 truncate">{user?.email}</div>
              </div>
            )}
            {sidebarOpen && (
              <button 
                onClick={logout} 
                className="text-[#1F1F1F]/60 hover:text-[#C75B12] transition-colors"
                title="Log Out"
              >
                <LogOut size={14} />
              </button>
            )}
          </div>
          {!sidebarOpen && (
            <button 
              onClick={logout} 
              className="sidebar-link justify-center mt-1 w-full"
              title="Log Out"
            >
              <LogOut size={16} />
            </button>
          )}
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto">
        <div className="page-enter min-h-screen p-6 sm:p-8 bg-[#F7F4ED]">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
