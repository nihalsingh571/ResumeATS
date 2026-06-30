import { useQuery } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import { analyticsApi } from '../../api/client'
import { CheckCircle, XCircle, TrendingUp, Eye, Download, Loader2 } from 'lucide-react'

const scoreColor = (s: number) => s >= 70 ? '#10b981' : s >= 50 ? '#f59e0b' : '#ef4444'
const scoreLabel = (s: number) => s >= 70 ? 'Strong' : s >= 50 ? 'Moderate' : 'Weak'

export default function ATSDashboard() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: ats, isLoading } = useQuery({
    queryKey: ['ats', id],
    queryFn: () => analyticsApi.ats(Number(id)).then(r => r.data),
    enabled: !!id,
  })

  if (isLoading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '60vh', flexDirection: 'column', gap: '16px' }}>
      <Loader2 size={40} color="var(--color-brand-primary)" style={{ animation: 'spin 1s linear infinite' }} />
      <p style={{ color: 'var(--color-text-secondary)' }}>Loading ATS Analysis...</p>
    </div>
  )

  if (!ats) return <div>Analysis not found.</div>

  const overall = ats.overall_score || 0

  return (
    <div className="animate-fade-in-up">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>ATS Analysis Dashboard</h1>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>Detailed breakdown of your tailored resume's ATS performance.</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button className="btn-ghost" onClick={() => navigate(`/preview/${id}`)}>
            <Eye size={15} style={{ marginRight: '6px', verticalAlign: 'middle' }} /> Preview Resume
          </button>
          <a href={`/api/output/${id}/download/pdf/`} className="btn-brand" style={{ padding: '10px 20px', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '6px', borderRadius: '12px' }}>
            <Download size={15} /> Download PDF
          </a>
        </div>
      </div>

      {/* ── Overall Score Ring ──────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: 'auto 1fr', gap: '24px', marginBottom: '24px' }}>
        <div className="glass-card" style={{ padding: '32px', textAlign: 'center', minWidth: '200px' }}>
          <svg width="140" height="140" viewBox="0 0 140 140">
            <circle cx="70" cy="70" r="58" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="12" />
            <circle
              cx="70" cy="70" r="58" fill="none"
              stroke={scoreColor(overall)} strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={`${(overall / 100) * 364.4} 364.4`}
              transform="rotate(-90 70 70)"
              style={{ transition: 'stroke-dasharray 1.2s ease' }}
            />
            <text x="70" y="65" textAnchor="middle" fill="white" fontSize="28" fontWeight="800">{overall.toFixed(0)}</text>
            <text x="70" y="85" textAnchor="middle" fill="#94a3b8" fontSize="11">/100 ATS Score</text>
          </svg>
          <div style={{ marginTop: '12px', fontWeight: 600, color: scoreColor(overall), fontSize: '16px' }}>
            {scoreLabel(overall)} Match
          </div>
        </div>

        {/* Score Breakdown */}
        <div className="glass-card" style={{ padding: '28px' }}>
          <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)', marginBottom: '20px', fontWeight: 600 }}>SCORE BREAKDOWN</div>
          {[
            { label: 'Keyword Match',     val: ats.keyword_match,    weight: '30%' },
            { label: 'Semantic Match',    val: ats.semantic_match,   weight: '30%' },
            { label: 'Skill Relevance',   val: ats.skill_relevance,  weight: '20%' },
            { label: 'Project Relevance', val: ats.project_relevance,weight: '20%' },
            { label: 'Readability',       val: ats.readability,      weight: 'info' },
          ].map(({ label, val, weight }) => (
            <div key={label} style={{ marginBottom: '16px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px', fontSize: '13px' }}>
                <span style={{ color: 'var(--color-text-secondary)' }}>{label}</span>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <span style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>Weight: {weight}</span>
                  <span style={{ fontWeight: 700, color: scoreColor(val || 0) }}>{(val || 0).toFixed(0)}%</span>
                </div>
              </div>
              <div style={{ height: 6, background: 'rgba(255,255,255,0.06)', borderRadius: 3 }}>
                <div style={{
                  height: '100%', width: `${val || 0}%`,
                  background: `linear-gradient(90deg, ${scoreColor(val || 0)}, ${scoreColor(val || 0)}88)`,
                  borderRadius: 3, transition: 'width 1s ease'
                }} />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ── Keywords ────────────────────────────────────────────────────── */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '24px' }}>
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle size={14} color="#10b981" /> MATCHED KEYWORDS ({ats.matched_keywords?.length || 0})
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {(ats.matched_keywords || []).map((kw: string) => (
              <span key={kw} className="badge-matched">{kw}</span>
            ))}
            {(!ats.matched_keywords?.length) && <span style={{ color: 'var(--color-text-muted)', fontSize: '13px' }}>None matched</span>}
          </div>
        </div>

        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <XCircle size={14} color="#ef4444" /> MISSING KEYWORDS ({ats.missing_keywords?.length || 0})
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {(ats.missing_keywords || []).map((kw: string) => (
              <span key={kw} className="badge-missing">{kw}</span>
            ))}
            {(!ats.missing_keywords?.length) && <span style={{ color: '#10b981', fontSize: '13px' }}>All keywords covered! ✓</span>}
          </div>
        </div>
      </div>

      {/* ── Project Ranking ─────────────────────────────────────────────── */}
      {ats.project_ranking?.length > 0 && (
        <div className="glass-card" style={{ padding: '24px', marginBottom: '24px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <TrendingUp size={14} /> PROJECT RELEVANCE RANKING
          </div>
          {ats.project_ranking.map((pr: any) => (
            <div key={pr.title} style={{
              display: 'flex', alignItems: 'center', gap: '16px', padding: '14px 16px',
              marginBottom: '8px', background: 'rgba(255,255,255,0.03)', borderRadius: '10px',
              border: pr.rank === 1 ? '1px solid rgba(99,102,241,0.3)' : '1px solid transparent',
            }}>
              <div style={{ fontWeight: 700, fontSize: '20px', minWidth: '32px', color: pr.rank === 1 ? 'var(--color-brand-primary)' : 'var(--color-text-secondary)' }}>
                #{pr.rank}
              </div>
              <div style={{ flex: 1 }}>
                <div style={{ fontWeight: 600, fontSize: '14px', marginBottom: '4px' }}>{pr.title}</div>
                <div style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>
                  Semantic: {(pr.semantic_score * 100).toFixed(0)}% • Tech Overlap: {(pr.tech_overlap * 100).toFixed(0)}%
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontWeight: 700, fontSize: '18px', color: scoreColor(pr.score * 100) }}>
                  {(pr.score * 100).toFixed(0)}%
                </div>
                <div style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>relevance</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ── Suggestions ─────────────────────────────────────────────────── */}
      {ats.suggestions?.length > 0 && (
        <div className="glass-card" style={{ padding: '24px' }}>
          <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-text-secondary)', marginBottom: '16px' }}>
            IMPROVEMENT SUGGESTIONS
          </div>
          {ats.suggestions.map((s: any, i: number) => (
            <div key={i} style={{
              padding: '16px', marginBottom: '12px', borderRadius: '10px',
              background: s.priority === 'high' ? 'rgba(239,68,68,0.06)' : s.priority === 'medium' ? 'rgba(245,158,11,0.06)' : 'rgba(99,102,241,0.06)',
              border: `1px solid ${s.priority === 'high' ? 'rgba(239,68,68,0.2)' : s.priority === 'medium' ? 'rgba(245,158,11,0.2)' : 'rgba(99,102,241,0.2)'}`,
            }}>
              <div style={{ fontWeight: 600, fontSize: '13px', marginBottom: '6px', color: s.priority === 'high' ? '#fca5a5' : s.priority === 'medium' ? '#fcd34d' : '#a5b4fc' }}>
                {s.priority.toUpperCase()} PRIORITY — {s.message}
              </div>
              <div style={{ fontSize: '12px', color: 'var(--color-text-secondary)' }}>💡 {s.action}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
