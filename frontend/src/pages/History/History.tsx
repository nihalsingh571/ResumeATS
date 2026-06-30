import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { historyApi, downloadApi } from '../../api/client'
import { FileText, Download, Eye, Trash2, Calendar, Building2, Loader2 } from 'lucide-react'
import type { HistoryItem } from '../../types'

const scoreColor = (s: number | null) => {
  if (!s) return 'var(--color-text-muted)'
  return s >= 70 ? '#10b981' : s >= 50 ? '#f59e0b' : '#ef4444'
}

export default function History() {
  const navigate = useNavigate()
  const { data: items, isLoading, refetch } = useQuery<HistoryItem[]>({
    queryKey: ['history'],
    queryFn: () => historyApi.list().then(r => r.data),
  })

  const handleDelete = async (id: number) => {
    if (!confirm('Delete this tailored resume?')) return
    await historyApi.delete(id)
    refetch()
  }

  if (isLoading) return (
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '60vh', flexDirection: 'column', gap: '16px' }}>
      <Loader2 size={32} color="var(--color-brand-primary)" style={{ animation: 'spin 1s linear infinite' }} />
      <p style={{ color: 'var(--color-text-secondary)' }}>Loading history...</p>
    </div>
  )

  return (
    <div className="animate-fade-in-up">
      <div style={{ marginBottom: '32px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '8px' }}>Resume History</h1>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
          All your tailored resumes — preview, download, or delete.
        </p>
      </div>

      {!items?.length ? (
        <div className="glass-card" style={{ padding: '60px', textAlign: 'center' }}>
          <FileText size={48} color="var(--color-text-muted)" style={{ margin: '0 auto 16px' }} />
          <div style={{ fontSize: '18px', fontWeight: 600, marginBottom: '8px' }}>No Tailored Resumes Yet</div>
          <div style={{ color: 'var(--color-text-secondary)', fontSize: '14px', marginBottom: '24px' }}>
            Paste a job description and generate your first tailored resume.
          </div>
          <button className="btn-brand" onClick={() => navigate('/analyze')}>
            Tailor Your First Resume →
          </button>
        </div>
      ) : (
        <div style={{ display: 'grid', gap: '12px' }}>
          {items.map(item => (
            <div key={item.id} className="glass-card glass-card-hover" style={{ padding: '20px 24px', display: 'flex', alignItems: 'center', gap: '20px' }}>
              {/* ATS Score */}
              <div style={{
                width: 56, height: 56, borderRadius: '12px', flexShrink: 0,
                background: item.ats_score ? 'rgba(99,102,241,0.1)' : 'rgba(255,255,255,0.05)',
                border: '1px solid rgba(99,102,241,0.2)',
                display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
              }}>
                <div style={{ fontSize: '18px', fontWeight: 800, color: scoreColor(item.ats_score), lineHeight: 1 }}>
                  {item.ats_score ? item.ats_score.toFixed(0) : '—'}
                </div>
                <div style={{ fontSize: '9px', color: 'var(--color-text-muted)' }}>ATS</div>
              </div>

              {/* Info */}
              <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontWeight: 600, fontSize: '15px', marginBottom: '4px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {item.role || 'Unknown Role'}
                </div>
                <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
                  {item.company && (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px', color: 'var(--color-text-secondary)' }}>
                      <Building2 size={12} /> {item.company}
                    </div>
                  )}
                  <div style={{ display: 'flex', alignItems: 'center', gap: '4px', fontSize: '12px', color: 'var(--color-text-muted)' }}>
                    <Calendar size={12} /> {new Date(item.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}
                  </div>
                  <div style={{
                    fontSize: '11px', padding: '2px 8px', borderRadius: '999px',
                    background: item.status === 'done' ? 'rgba(16,185,129,0.1)' : 'rgba(245,158,11,0.1)',
                    color: item.status === 'done' ? '#10b981' : '#f59e0b',
                    border: `1px solid ${item.status === 'done' ? 'rgba(16,185,129,0.2)' : 'rgba(245,158,11,0.2)'}`,
                  }}>
                    {item.status}
                  </div>
                </div>
              </div>

              {/* Actions */}
              <div style={{ display: 'flex', gap: '8px', flexShrink: 0 }}>
                <button
                  className="btn-ghost"
                  onClick={() => navigate(`/results/${item.id}`)}
                  style={{ padding: '8px 14px', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '5px' }}
                  title="View ATS Analysis"
                >
                  <Eye size={14} /> ATS
                </button>
                {item.pdf_available && (
                  <a
                    href={downloadApi.pdf(item.id)}
                    className="btn-ghost"
                    style={{ padding: '8px 14px', fontSize: '13px', display: 'inline-flex', alignItems: 'center', gap: '5px', textDecoration: 'none' }}
                    title="Download PDF"
                  >
                    <Download size={14} /> PDF
                  </a>
                )}
                <a
                  href={downloadApi.docx(item.id)}
                  className="btn-ghost"
                  style={{ padding: '8px 14px', fontSize: '13px', display: 'inline-flex', alignItems: 'center', gap: '5px', textDecoration: 'none' }}
                  title="Download DOCX"
                >
                  <FileText size={14} /> DOCX
                </a>
                <button
                  className="btn-ghost"
                  onClick={() => handleDelete(item.id)}
                  style={{ padding: '8px', color: 'var(--color-brand-danger)', border: '1px solid rgba(239,68,68,0.2)' }}
                  title="Delete"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
