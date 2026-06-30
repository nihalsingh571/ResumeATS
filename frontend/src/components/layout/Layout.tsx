import { Outlet, NavLink } from 'react-router-dom'
import {
  LayoutDashboard, Upload, Sparkles, History,
  Brain, Code2
} from 'lucide-react'

const navItems = [
  { to: '/',        icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/upload',  icon: Upload,          label: 'Master Resume' },
  { to: '/projects',icon: Code2,           label: 'Project Bank' },
  { to: '/analyze', icon: Sparkles,        label: 'Tailor Resume' },
  { to: '/history', icon: History,         label: 'History' },
]

export default function Layout() {
  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {/* ── Sidebar ─────────────────────────────────────────────────────── */}
      <aside className="sidebar" style={{
        width: '240px', flexShrink: 0, display: 'flex',
        flexDirection: 'column', padding: '24px 0', overflow: 'auto'
      }}>
        {/* Logo */}
        <div style={{ padding: '0 20px 32px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <div style={{
              width: 36, height: 36, borderRadius: '10px',
              background: 'var(--gradient-brand)',
              display: 'flex', alignItems: 'center', justifyContent: 'center'
            }}>
              <Brain size={18} color="white" />
            </div>
            <div>
              <div style={{ fontWeight: 700, fontSize: '14px', color: 'var(--color-text-primary)' }}>
                ResumeATS
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>
                AI Powered
              </div>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav style={{ flex: 1, padding: '0 12px' }}>
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              style={({ isActive }) => ({
                display: 'flex', alignItems: 'center', gap: '10px',
                padding: '10px 12px', marginBottom: '4px',
                borderRadius: '10px', textDecoration: 'none', fontSize: '14px',
                fontWeight: isActive ? 600 : 400,
                color: isActive ? 'var(--color-text-primary)' : 'var(--color-text-secondary)',
                background: isActive ? 'rgba(99,102,241,0.15)' : 'transparent',
                border: isActive ? '1px solid rgba(99,102,241,0.25)' : '1px solid transparent',
                transition: 'all 0.2s',
              })}
            >
              <Icon size={17} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* User + Logout */}
        <div style={{ padding: '16px 20px', borderTop: '1px solid var(--color-border)' }}>
          <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--color-brand-primary)', marginBottom: '2px' }}>
            Local Mode
          </div>
          <div style={{ fontSize: '11px', color: 'var(--color-text-secondary)' }}>
            Single User Workspace
          </div>
        </div>
      </aside>

      {/* ── Main Content ─────────────────────────────────────────────────── */}
      <main style={{
        flex: 1, overflow: 'auto', padding: '32px',
        background: 'var(--color-bg-primary)',
      }}>
        <Outlet />
      </main>
    </div>
  )
}
