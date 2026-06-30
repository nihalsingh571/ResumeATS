import { useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Upload, FileText, CheckCircle, AlertCircle, Loader2, X, Shield } from 'lucide-react'
import { resumeApi } from '../../api/client'

export default function UploadResume() {
  const [file, setFile] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState<any>(null)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const handleFile = (f: File) => {
    const ext = f.name.split('.').pop()?.toLowerCase()
    if (!['pdf', 'docx'].includes(ext || '')) {
      setError('Only PDF and DOCX files are supported.')
      return
    }
    if (f.size > 10 * 1024 * 1024) {
      setError('File must be under 10MB.')
      return
    }
    setError('')
    setFile(f)
  }

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const f = e.dataTransfer.files[0]
    if (f) handleFile(f)
  }, [])

  const handleUpload = async () => {
    if (!file) return
    setLoading(true)
    setError('')
    try {
      const { data } = await resumeApi.upload(file)
      setSuccess(data)
    } catch (err: any) {
      setError(err.response?.data?.error || 'Upload failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const immutableSections = [
    'Personal Information (Name, Phone, Email, LinkedIn, GitHub)',
    'Education (Institution, Degree, CGPA, Year, Location)',
    'Training (Title, Organization, Dates, All Bullets)',
    'Certifications (Name, Issuer, Date)',
    'Project Titles and Dates',
  ]

  const editableSections = [
    'Project Order (AI reorders by JD relevance)',
    'Project Bullet Points (AI rewrites using only existing facts)',
    'Skills Order (Most relevant skills appear first)',
  ]

  return (
    <div className="animate-fade-in-up">
      <div style={{ marginBottom: '32px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>
          Upload Master Resume
        </h1>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
          Upload once. The AI uses this as your permanent knowledge base.
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        {/* ── Upload Zone ───────────────────────────────────────────────── */}
        <div>
          {!success ? (
            <>
              {/* Drop Zone */}
              <div
                onDragOver={e => { e.preventDefault(); setDragging(true) }}
                onDragLeave={() => setDragging(false)}
                onDrop={onDrop}
                onClick={() => document.getElementById('file-input')?.click()}
                style={{
                  border: `2px dashed ${dragging ? 'var(--color-brand-primary)' : file ? 'rgba(16,185,129,0.5)' : 'var(--color-border)'}`,
                  borderRadius: '16px',
                  padding: '48px 24px',
                  textAlign: 'center',
                  cursor: 'pointer',
                  background: dragging ? 'rgba(99,102,241,0.05)' : 'var(--glass-bg)',
                  transition: 'all 0.2s',
                  marginBottom: '16px',
                }}
              >
                <input
                  id="file-input" type="file" accept=".pdf,.docx"
                  style={{ display: 'none' }}
                  onChange={e => e.target.files?.[0] && handleFile(e.target.files[0])}
                />
                {file ? (
                  <>
                    <FileText size={40} color="#10b981" style={{ margin: '0 auto 16px' }} />
                    <div style={{ fontWeight: 600, marginBottom: '4px' }}>{file.name}</div>
                    <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)' }}>
                      {(file.size / 1024).toFixed(1)} KB
                    </div>
                    <button
                      onClick={e => { e.stopPropagation(); setFile(null) }}
                      style={{ marginTop: '12px', background: 'none', border: 'none', cursor: 'pointer', color: 'var(--color-brand-danger)' }}
                    >
                      <X size={16} /> Remove
                    </button>
                  </>
                ) : (
                  <>
                    <Upload size={40} color="var(--color-text-muted)" style={{ margin: '0 auto 16px' }} />
                    <div style={{ fontWeight: 600, marginBottom: '8px' }}>
                      Drag & drop your resume here
                    </div>
                    <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>
                      or click to browse files
                    </div>
                    <div style={{ fontSize: '12px', color: 'var(--color-text-muted)' }}>
                      Supports PDF and DOCX • Max 10MB
                    </div>
                  </>
                )}
              </div>

              {error && (
                <div style={{
                  display: 'flex', gap: '8px', alignItems: 'flex-start',
                  background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.2)',
                  borderRadius: '10px', padding: '12px 16px', marginBottom: '16px', fontSize: '13px', color: '#fca5a5',
                }}>
                  <AlertCircle size={16} style={{ flexShrink: 0, marginTop: '1px' }} />
                  {error}
                </div>
              )}

              <button
                className="btn-brand" onClick={handleUpload} disabled={!file || loading}
                style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', opacity: (!file || loading) ? 0.6 : 1 }}
              >
                {loading ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> Parsing Resume...</> : 'Upload & Parse Resume'}
              </button>
            </>
          ) : (
            /* ── Success State ─── */
            <div className="glass-card" style={{ padding: '32px', textAlign: 'center' }}>
              <CheckCircle size={48} color="#10b981" style={{ margin: '0 auto 20px' }} />
              <div style={{ fontWeight: 700, fontSize: '18px', marginBottom: '8px' }}>
                Resume Parsed Successfully!
              </div>
              <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', marginBottom: '24px' }}>
                Found: {success.summary.projects} projects, {success.summary.certifications} certifications,{' '}
                {success.summary.skill_categories} skill categories
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px', marginBottom: '24px' }}>
                {Object.entries(success.summary).map(([k, v]) => (
                  <div key={k} className="glass-card" style={{ padding: '12px', textAlign: 'left' }}>
                    <div style={{ fontSize: '20px', fontWeight: 700, color: 'var(--color-brand-primary)' }}>{v as number}</div>
                    <div style={{ fontSize: '11px', color: 'var(--color-text-secondary)', textTransform: 'capitalize' }}>{k.replace(/_/g, ' ')}</div>
                  </div>
                ))}
              </div>
              <button className="btn-brand" onClick={() => navigate('/analyze')} style={{ width: '100%' }}>
                Tailor Resume for a Job →
              </button>
            </div>
          )}
        </div>

        {/* ── AI Policy ─────────────────────────────────────────────────── */}
        <div>
          <div className="glass-card" style={{ padding: '24px', marginBottom: '16px' }}>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '16px' }}>
              <Shield size={18} color="#ef4444" />
              <div style={{ fontWeight: 600, fontSize: '14px' }}>🔒 Immutable Sections</div>
            </div>
            <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
              AI is permanently prohibited from modifying:
            </div>
            {immutableSections.map(s => (
              <div key={s} style={{ display: 'flex', gap: '8px', marginBottom: '8px', fontSize: '12px', color: '#fca5a5' }}>
                <span>🔒</span> {s}
              </div>
            ))}
          </div>

          <div className="glass-card" style={{ padding: '24px' }}>
            <div style={{ display: 'flex', gap: '10px', alignItems: 'center', marginBottom: '16px' }}>
              <Shield size={18} color="#10b981" />
              <div style={{ fontWeight: 600, fontSize: '14px' }}>✏️ AI-Editable Sections</div>
            </div>
            <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
              AI may only adjust:
            </div>
            {editableSections.map(s => (
              <div key={s} style={{ display: 'flex', gap: '8px', marginBottom: '8px', fontSize: '12px', color: '#6ee7b7' }}>
                <span>✏️</span> {s}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
