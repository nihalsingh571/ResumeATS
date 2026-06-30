import { useParams } from 'react-router-dom'
import { useState, useEffect } from 'react'
import { Download, FileText, ExternalLink, AlertCircle, Loader2 } from 'lucide-react'
import { downloadApi, generateApi } from '../../api/client'

export default function ResumePreview() {
  const { id } = useParams<{ id: string }>()
  const pdfUrl = `/api/output/${id}/download/pdf/`
  const docxUrl = downloadApi.docx(Number(id))

  const [pdfAvailable, setPdfAvailable] = useState<boolean | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!id) return
    generateApi.get(Number(id))
      .then((res) => {
        setPdfAvailable(!!res.data.pdf_available)
      })
      .catch((err) => {
        console.error('Failed to fetch resume details:', err)
        setPdfAvailable(false)
      })
      .finally(() => {
        setLoading(false)
      })
  }, [id])

  return (
    <div className="animate-fade-in-up" style={{ height: 'calc(100vh - 64px)', display: 'flex', flexDirection: 'column' }}>
      {/* ── Toolbar ────────────────────────────────────────────────────── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px', flexWrap: 'wrap', gap: '12px' }}>
        <div>
          <h1 style={{ fontSize: '20px', fontWeight: 700, marginBottom: '4px' }}>Resume Preview</h1>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '13px' }}>Tailored Resume #{id}</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <a
            href={docxUrl}
            className="btn-ghost"
            style={{ display: 'inline-flex', alignItems: 'center', gap: '6px', padding: '10px 20px', textDecoration: 'none' }}
          >
            <FileText size={15} /> Download DOCX
          </a>
          <a
            href={pdfUrl}
            className="btn-brand"
            style={{ 
              display: 'inline-flex', 
              alignItems: 'center', 
              gap: '6px', 
              padding: '10px 20px', 
              textDecoration: 'none', 
              borderRadius: '12px',
              opacity: pdfAvailable ? 1 : 0.6,
              pointerEvents: pdfAvailable ? 'auto' : 'none'
            }}
          >
            <Download size={15} /> Download PDF
          </a>
          <a
            href={pdfUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-ghost"
            style={{ 
              display: 'inline-flex', 
              alignItems: 'center', 
              gap: '6px', 
              padding: '10px 20px', 
              textDecoration: 'none',
              opacity: pdfAvailable ? 1 : 0.6,
              pointerEvents: pdfAvailable ? 'auto' : 'none'
            }}
          >
            <ExternalLink size={15} /> Open in New Tab
          </a>
        </div>
      </div>

      {/* ── PDF Viewer / Placeholder ───────────────────────────────────── */}
      <div className="glass-card" style={{ flex: 1, padding: '8px', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
        {loading ? (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '12px' }}>
            <Loader2 size={32} className="animate-spin text-brand" />
            <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>Loading resume preview...</p>
          </div>
        ) : pdfAvailable ? (
          <iframe
            src={pdfUrl}
            title="Tailored Resume Preview"
            style={{ width: '100%', height: '100%', border: 'none', borderRadius: '10px', background: 'white' }}
          />
        ) : (
          <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '24px', textAlign: 'center' }}>
            <AlertCircle size={48} style={{ color: '#ef4444', marginBottom: '16px' }} />
            <h3 style={{ fontSize: '18px', fontWeight: 600, marginBottom: '8px', color: 'var(--color-text-primary)' }}>PDF Preview Unavailable</h3>
            <p style={{ color: 'var(--color-text-secondary)', maxWidth: '480px', marginBottom: '24px', fontSize: '14px', lineHeight: '1.5' }}>
              LibreOffice is not installed on the host system, which is required to convert the tailored Word document (.docx) to PDF format.
            </p>
            
            <div style={{ 
              background: 'rgba(255,255,255,0.03)', 
              border: '1px solid rgba(255,255,255,0.08)', 
              padding: '20px', 
              borderRadius: '12px', 
              textAlign: 'left', 
              maxWidth: '520px', 
              width: '100%', 
              marginBottom: '24px' 
            }}>
              <h4 style={{ fontSize: '14px', fontWeight: 600, marginBottom: '10px', color: 'var(--color-text-primary)' }}>How to enable PDF Generation:</h4>
              <ol style={{ fontSize: '13px', color: 'var(--color-text-secondary)', paddingLeft: '20px', display: 'flex', flexDirection: 'column', gap: '8px', lineHeight: '1.4' }}>
                <li>Download and install LibreOffice (with default settings).</li>
                <li>Restart this application.</li>
                <li>Future generated resumes will automatically have PDF versions enabled.</li>
              </ol>
            </div>
            
            <div style={{ display: 'flex', gap: '16px' }}>
              <a href={docxUrl} className="btn-brand" style={{ padding: '10px 24px', textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: '8px', borderRadius: '12px' }}>
                <FileText size={16} /> Download DOCX Version
              </a>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
