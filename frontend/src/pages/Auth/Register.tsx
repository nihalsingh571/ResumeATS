import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Brain, Mail, Lock, User, Loader2 } from 'lucide-react'
import { authApi } from '../../api/client'

export default function Register() {
  const [form, setForm] = useState({ username: '', email: '', password: '', password_confirm: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm(prev => ({ ...prev, [e.target.name]: e.target.value }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (form.password !== form.password_confirm) {
      setError('Passwords do not match.')
      return
    }
    setError('')
    setLoading(true)
    try {
      await authApi.register(form)
      navigate('/login')
    } catch (err: any) {
      const data = err.response?.data
      setError(data?.email?.[0] || data?.username?.[0] || data?.detail || 'Registration failed.')
    } finally {
      setLoading(false)
    }
  }

  const fields = [
    { name: 'username',         label: 'Username',         type: 'text',     icon: User,  placeholder: 'nihalsingh' },
    { name: 'email',            label: 'Email Address',    type: 'email',    icon: Mail,  placeholder: 'nihal@example.com' },
    { name: 'password',         label: 'Password',         type: 'password', icon: Lock,  placeholder: 'Min 8 characters' },
    { name: 'password_confirm', label: 'Confirm Password', type: 'password', icon: Lock,  placeholder: 'Repeat password' },
  ] as const

  return (
    <div style={{
      minHeight: '100vh', display: 'flex', alignItems: 'center',
      justifyContent: 'center', background: 'var(--color-bg-primary)',
      backgroundImage: 'var(--gradient-glow)', padding: '20px',
    }}>
      <div className="glass-card animate-fade-in-up" style={{ width: '100%', maxWidth: '420px', padding: '48px 40px' }}>
        <div style={{ textAlign: 'center', marginBottom: '36px' }}>
          <div style={{
            width: 56, height: 56, borderRadius: '16px', background: 'var(--gradient-brand)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            margin: '0 auto 16px', boxShadow: '0 8px 24px rgba(99,102,241,0.4)',
          }}>
            <Brain size={28} color="white" />
          </div>
          <h1 style={{ fontSize: '22px', fontWeight: 700, marginBottom: '6px' }}>Create Account</h1>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
            Start tailoring your resume with AI
          </p>
        </div>

        {error && (
          <div style={{
            background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.3)',
            borderRadius: '10px', padding: '12px 16px', marginBottom: '20px',
            color: '#fca5a5', fontSize: '13px',
          }}>{error}</div>
        )}

        <form onSubmit={handleSubmit}>
          {fields.map(({ name, label, type, icon: Icon, placeholder }) => (
            <div key={name} style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '13px', fontWeight: 500, marginBottom: '8px', color: 'var(--color-text-secondary)' }}>
                {label}
              </label>
              <div style={{ position: 'relative' }}>
                <Icon size={16} style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)' }} />
                <input
                  type={type} name={name} className="input-glass" required
                  value={form[name]} onChange={handleChange}
                  placeholder={placeholder}
                  style={{ paddingLeft: '42px' }}
                />
              </div>
            </div>
          ))}

          <button type="submit" className="btn-brand" style={{ width: '100%', marginTop: '8px', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }} disabled={loading}>
            {loading ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> Creating...</> : 'Create Account'}
          </button>
        </form>

        <p style={{ textAlign: 'center', marginTop: '24px', fontSize: '14px', color: 'var(--color-text-secondary)' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--color-brand-primary)', textDecoration: 'none', fontWeight: 600 }}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
