import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sparkles, Building2, FileText, Loader2, AlertCircle, ChevronRight } from 'lucide-react'
import { jdApi, generateApi } from '../../api/client'
import { useResumeStore } from '../../store'

export default function AnalyzeJD() {
  const [jdText, setJdText] = useState('')
  const [company, setCompany] = useState('')
  const [analyzing, setAnalyzing] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [jdResult, setJdResult] = useState<any>(null)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const { setLastJdId, setLastGeneratedId } = useResumeStore()

  const handleAnalyze = async () => {
    if (jdText.trim().length < 50) {
      setError('Please paste a complete job description (minimum 50 characters).')
      return
    }
    setError('')
    setAnalyzing(true)
    try {
      const { data } = await jdApi.analyze(jdText, company)
      setJdResult(data)
      setLastJdId(data.jd_id)
    } catch (err: any) {
      setError(err.response?.data?.error || 'Analysis failed.')
    } finally {
      setAnalyzing(false)
    }
  }

  const handleGenerate = async () => {
    if (!jdResult?.jd_id) return
    setGenerating(true)
    setError('')
    try {
      const { data } = await generateApi.generate(jdResult.jd_id)
      setLastGeneratedId(data.generated_resume_id)
      navigate(`/results/${data.generated_resume_id}`)
    } catch (err: any) {
      setError(err.response?.data?.error || 'Generation failed.')
    } finally {
      setGenerating(false)
    }
  }

  const scoreColor = (score: number) => {
    if (score >= 70) return '#10b981'
    if (score >= 50) return '#f59e0b'
    return '#ef4444'
  }

  return (
    <div className="animate-fade-in-up">
      <div style={{ marginBottom: '32px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>
          Tailor Resume to Job Description
        </h1>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
          Paste any job description. The AI will analyze, rank projects, and generate a tailored resume.
        </p>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: jdResult ? '1fr 1fr' : '1fr', gap: '24px' }}>
        {/* ── JD Input ──────────────────────────────────────────────────── */}
        <div>
          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', fontSize: '13px', fontWeight: 500, marginBottom: '8px', color: 'var(--color-text-secondary)' }}>
              Company Name (optional)
            </label>
            <div style={{ position: 'relative' }}>
              <Building2 size={16} style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)' }} />
              <input
                className="input-glass" value={company}
                onChange={e => setCompany(e.target.value)}
                placeholder="e.g. Google, Amazon, Infosys..."
                style={{ paddingLeft: '42px' }}
              />
            </div>
          </div>

          <div style={{ marginBottom: '16px' }}>
            <label style={{ display: 'block', fontSize: '13px', fontWeight: 500, marginBottom: '8px', color: 'var(--color-text-secondary)' }}>
              Job Description *
            </label>
            <textarea
              className="input-glass"
              value={jdText}
              onChange={e => setJdText(e.target.value)}
              placeholder="Paste the full job description here...

We are looking for a Backend Engineer with experience in:
- Python / Django / REST APIs
- Docker, Kubernetes
- AWS, CI/CD pipelines
..."
              rows={16}
              style={{ resize: 'vertical', lineHeight: 1.6, fontFamily: 'inherit' }}
            />
            <div style={{ textAlign: 'right', fontSize: '12px', color: 'var(--color-text-muted)', marginTop: '4px' }}>
              {jdText.length} characters
            </div>
          </div>

          {error && (
            <div style={{
              display: 'flex', gap: '8px', background: 'rgba(239,68,68,0.08)',
              border: '1px solid rgba(239,68,68,0.2)', borderRadius: '10px',
              padding: '12px 16px', marginBottom: '16px', fontSize: '13px', color: '#fca5a5',
            }}>
              <AlertCircle size={16} style={{ flexShrink: 0 }} />
              {error}
            </div>
          )}

          <button
            className="btn-brand" onClick={handleAnalyze}
            disabled={analyzing || jdText.length < 50}
            style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', opacity: jdText.length < 50 ? 0.5 : 1 }}
          >
            {analyzing
              ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> Analyzing JD...</>
              : <><Sparkles size={16} /> Analyze Job Description</>
            }
          </button>
        </div>

        {/* ── JD Analysis Results ───────────────────────────────────────── */}
        {jdResult && (
          <div>
            <div className="glass-card" style={{ padding: '24px', marginBottom: '16px' }}>
              <div style={{ marginBottom: '20px' }}>
                <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Role Detected</div>
                <div style={{ fontWeight: 700, fontSize: '18px' }}>{jdResult.role_title || 'Not specified'}</div>
                {jdResult.company_name && <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)' }}>@ {jdResult.company_name}</div>}
              </div>

              {/* ATS Preview Score */}
              <div style={{
                background: 'rgba(99,102,241,0.08)', border: '1px solid rgba(99,102,241,0.2)',
                borderRadius: '12px', padding: '20px', marginBottom: '20px',
              }}>
                <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '12px' }}>
                  PRE-GENERATION ATS PREVIEW
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                  <div style={{ fontSize: '40px', fontWeight: 800, color: scoreColor(jdResult.ats_preview.overall_score) }}>
                    {jdResult.ats_preview.overall_score.toFixed(0)}
                    <span style={{ fontSize: '18px', color: 'var(--color-text-secondary)' }}>/100</span>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)' }}>Overall ATS Score</div>
                    <div style={{ fontSize: '12px', color: scoreColor(jdResult.ats_preview.overall_score), fontWeight: 600 }}>
                      {jdResult.ats_preview.overall_score >= 70 ? 'Strong Match' : jdResult.ats_preview.overall_score >= 50 ? 'Moderate Match' : 'Low Match'}
                    </div>
                  </div>
                </div>
                {[
                  { label: 'Keyword Match', val: jdResult.ats_preview.keyword_match },
                  { label: 'Semantic Match', val: jdResult.ats_preview.semantic_match },
                  { label: 'Skill Relevance', val: jdResult.ats_preview.skill_relevance },
                  { label: 'Project Relevance', val: jdResult.ats_preview.project_relevance },
                ].map(({ label, val }) => (
                  <div key={label} style={{ marginBottom: '10px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', marginBottom: '4px' }}>
                      <span style={{ color: 'var(--color-text-secondary)' }}>{label}</span>
                      <span style={{ fontWeight: 600, color: scoreColor(val) }}>{val.toFixed(0)}%</span>
                    </div>
                    <div style={{ height: 4, background: 'rgba(255,255,255,0.08)', borderRadius: 2 }}>
                      <div style={{ height: '100%', width: `${val}%`, background: scoreColor(val), borderRadius: 2, transition: 'width 0.8s ease' }} />
                    </div>
                  </div>
                ))}
              </div>

              {/* Tech Keywords */}
              <div style={{ marginBottom: '16px' }}>
                <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>DETECTED TECHNOLOGIES</div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
                  {jdResult.tech_keywords.slice(0, 12).map((kw: string) => (
                    <span key={kw} className="badge-tech">{kw}</span>
                  ))}
                </div>
              </div>

              {/* Project Ranking Preview */}
              {jdResult.ats_preview.project_ranking?.length > 0 && (
                <div style={{ marginBottom: '20px' }}>
                  <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>SUGGESTED PROJECT ORDER</div>
                  {jdResult.ats_preview.project_ranking.map((pr: any, i: number) => (
                    <div key={pr.title} style={{
                      display: 'flex', alignItems: 'center', gap: '12px',
                      padding: '8px 12px', marginBottom: '6px',
                      background: 'rgba(255,255,255,0.03)', borderRadius: '8px',
                    }}>
                      <div style={{ fontWeight: 700, color: 'var(--color-brand-primary)', fontSize: '16px', minWidth: '24px' }}>
                        #{i + 1}
                      </div>
                      <div style={{ flex: 1, fontSize: '13px', fontWeight: 500 }}>{pr.title}</div>
                      <div style={{ fontSize: '12px', color: scoreColor(pr.score * 100), fontWeight: 600 }}>
                        {(pr.score * 100).toFixed(0)}%
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <button
                className="btn-brand" onClick={handleGenerate} disabled={generating}
                style={{ width: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}
              >
                {generating
                  ? <><Loader2 size={16} style={{ animation: 'spin 1s linear infinite' }} /> Generating Tailored Resume...</>
                  : <><FileText size={16} /> Generate Tailored Resume <ChevronRight size={16} /></>
                }
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
