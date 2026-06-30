import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Upload, Sparkles, History, CheckCircle, AlertCircle, Brain, TrendingUp } from 'lucide-react'
import { resumeApi, generateApi } from '../../api/client'

export default function Dashboard() {
  const navigate = useNavigate()

  const { data: resume } = useQuery({
    queryKey: ['resume'],
    queryFn: () => resumeApi.get().then(r => r.data),
    retry: false,
  })

  const { data: ollamaStatus } = useQuery({
    queryKey: ['ollama-status'],
    queryFn: () => generateApi.ollamaStatus().then(r => r.data),
    retry: false,
    staleTime: 30000,
  })

  const hasResume = !!resume
  const resumeParsed = resume?.parse_status === 'done'

  const steps = [
    {
      icon: Upload,
      title: 'Upload Master Resume',
      description: 'Upload your resume once — it becomes your permanent knowledge base.',
      done: hasResume && resumeParsed,
      action: () => navigate('/upload'),
      cta: hasResume ? (resumeParsed ? 'Resume Parsed ✓' : 'Processing...') : 'Upload Resume',
    },
    {
      icon: Sparkles,
      title: 'Paste Job Description',
      description: 'Paste any JD and let AI tailor your resume for that specific role.',
      done: false,
      action: () => navigate('/analyze'),
      cta: 'Tailor Resume',
      disabled: !resumeParsed,
    },
    {
      icon: History,
      title: 'View History',
      description: 'Compare all your tailored resumes and download DOCX or PDF.',
      done: false,
      action: () => navigate('/history'),
      cta: 'View History',
      disabled: !resumeParsed,
    },
  ]

  return (
    <div className="animate-fade-in-up">
      {/* ── Header ──────────────────────────────────────────────────────── */}
      <div style={{ marginBottom: '40px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '8px' }}>
          <div style={{
            width: 44, height: 44, borderRadius: '12px', background: 'var(--gradient-brand)',
            display: 'flex', alignItems: 'center', justifyContent: 'center'
          }}>
            <Brain size={22} color="white" />
          </div>
          <div>
            <h1 style={{ fontSize: '24px', fontWeight: 700 }}>
              Welcome back, Nihal 👋
            </h1>
            <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
              Your AI Resume Tailoring Platform
            </p>
          </div>
        </div>
      </div>

      {/* ── Status Banners ───────────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '32px' }}>
        {/* Resume Status */}
        <div className="glass-card" style={{ padding: '20px', display: 'flex', alignItems: 'center', gap: '16px' }}>
          {resumeParsed
            ? <CheckCircle size={24} color="#10b981" />
            : <AlertCircle size={24} color="#f59e0b" />
          }
          <div>
            <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '2px' }}>
              {resumeParsed ? 'Master Resume Ready' : 'No Resume Uploaded'}
            </div>
            <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)' }}>
              {resumeParsed
                ? `${resume.projects?.length} projects, ${resume.skills?.length} skill categories`
                : 'Upload your CV to get started'
              }
            </div>
          </div>
        </div>

        {/* Ollama Status */}
        <div className="glass-card" style={{ padding: '20px', display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{
            width: 24, height: 24, borderRadius: '50%',
            background: ollamaStatus?.available ? '#10b981' : '#f59e0b',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            flexShrink: 0,
          }}>
            <div style={{ width: 8, height: 8, borderRadius: '50%', background: 'white' }} />
          </div>
          <div>
            <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '2px' }}>
              {ollamaStatus?.available ? 'Ollama AI Active' : 'Ollama Not Connected'}
            </div>
            <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)' }}>
              {ollamaStatus?.available
                ? `Model: ${ollamaStatus.model}`
                : 'NLP-only mode active (Install Ollama for AI rewriting)'
              }
            </div>
          </div>
        </div>
      </div>

      {/* ── Quick Start Steps ─────────────────────────────────────────────── */}
      <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '16px', color: 'var(--color-text-secondary)' }}>
        QUICK START
      </h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '40px' }}>
        {steps.map((step, i) => {
          const Icon = step.icon
          return (
            <div
              key={i}
              className="glass-card glass-card-hover"
              style={{ padding: '28px 24px', cursor: step.disabled ? 'default' : 'pointer', opacity: step.disabled ? 0.5 : 1 }}
              onClick={step.disabled ? undefined : step.action}
            >
              <div style={{
                width: 44, height: 44, borderRadius: '12px',
                background: step.done ? 'rgba(16,185,129,0.15)' : 'rgba(99,102,241,0.12)',
                border: step.done ? '1px solid rgba(16,185,129,0.3)' : '1px solid rgba(99,102,241,0.2)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                marginBottom: '16px',
              }}>
                <Icon size={20} color={step.done ? '#10b981' : '#818cf8'} />
              </div>
              <div style={{ fontWeight: 600, fontSize: '15px', marginBottom: '8px' }}>
                {step.title}
              </div>
              <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', marginBottom: '20px', lineHeight: 1.6 }}>
                {step.description}
              </div>
              <div style={{
                fontSize: '13px', fontWeight: 600,
                color: step.done ? '#10b981' : 'var(--color-brand-primary)',
              }}>
                {step.cta} →
              </div>
            </div>
          )
        })}
      </div>

      {/* ── Resume Summary (if loaded) ───────────────────────────────────── */}
      {resumeParsed && (
        <>
          <h2 style={{ fontSize: '16px', fontWeight: 600, marginBottom: '16px', color: 'var(--color-text-secondary)' }}>
            YOUR MASTER RESUME
          </h2>
          <div className="glass-card" style={{ padding: '28px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '20px' }}>
              <TrendingUp size={18} color="var(--color-brand-primary)" />
              <div style={{ fontWeight: 600, fontSize: '15px' }}>
                {resume.personal_info?.name}
              </div>
              <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)' }}>
                • {resume.personal_info?.email}
              </div>
            </div>
            <div style={{ display: 'flex', gap: '24px', flexWrap: 'wrap' }}>
              {[
                { label: 'Projects', value: resume.projects?.length || 0 },
                { label: 'Skills', value: resume.skills?.reduce((acc: number, s: any) => acc + s.skills.length, 0) || 0 },
                { label: 'Certifications', value: resume.certifications?.length || 0 },
                { label: 'Education', value: resume.education?.length || 0 },
              ].map(({ label, value }) => (
                <div key={label} style={{ textAlign: 'center' }}>
                  <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--color-brand-primary)' }}>{value}</div>
                  <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)' }}>{label}</div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
