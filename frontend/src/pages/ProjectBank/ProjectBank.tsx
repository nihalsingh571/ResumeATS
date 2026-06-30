import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { 
  Plus, Trash2, Edit3, Save, X, FileText, Code, 
  Calendar, GitFork, Search, AlertCircle, Info 
} from 'lucide-react'
import { resumeApi } from '../../api/client'

interface Project {
  id: number
  title: string
  tech_stack: string[]
  start_date: string
  end_date: string
  github_url: string
  bullets: Array<{ id: number; text: string; order: number }>
}

export default function ProjectBank() {
  const queryClient = useQueryClient()
  const [searchTerm, setSearchTerm] = useState('')
  
  // Modal states
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingProject, setEditingProject] = useState<Project | null>(null)
  
  // Form states
  const [title, setTitle] = useState('')
  const [techStackStr, setTechStackStr] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [githubUrl, setGithubUrl] = useState('')
  const [bulletsText, setBulletsText] = useState('')
  const [errorMsg, setErrorMsg] = useState('')

  // Query resume data
  const { data: resume, isLoading, error } = useQuery({
    queryKey: ['resume'],
    queryFn: () => resumeApi.get().then(r => r.data),
    retry: false,
  })

  const projects: Project[] = resume?.projects || []

  // Mutations
  const addMutation = useMutation({
    mutationFn: resumeApi.addProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume'] })
      closeModal()
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.error || 'Failed to add project.')
    }
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: any }) => resumeApi.updateProject(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume'] })
      closeModal()
    },
    onError: (err: any) => {
      setErrorMsg(err.response?.data?.error || 'Failed to update project.')
    }
  })

  const deleteMutation = useMutation({
    mutationFn: resumeApi.deleteProject,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resume'] })
    },
    onError: (err: any) => {
      alert(err.response?.data?.error || 'Failed to delete project.')
    }
  })

  const openAddModal = () => {
    setEditingProject(null)
    setTitle('')
    setTechStackStr('')
    setStartDate('')
    setEndDate('')
    setGithubUrl('')
    setBulletsText('')
    setErrorMsg('')
    setIsModalOpen(true)
  }

  const openEditModal = (project: Project) => {
    setEditingProject(project)
    setTitle(project.title)
    setTechStackStr(project.tech_stack.join(', '))
    setStartDate(project.start_date)
    setEndDate(project.end_date)
    setGithubUrl(project.github_url || '')
    setBulletsText(project.bullets.map(b => b.text).join('\n'))
    setErrorMsg('')
    setIsModalOpen(true)
  }

  const closeModal = () => {
    setIsModalOpen(false)
    setEditingProject(null)
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setErrorMsg('')

    if (!title.trim()) {
      setErrorMsg('Project title is required.')
      return
    }

    const tech_stack = techStackStr
      .split(',')
      .map(s => s.trim())
      .filter(s => s.length > 0)

    const bullets = bulletsText
      .split('\n')
      .map(s => s.trim())
      .filter(s => s.length > 0)

    if (bullets.length === 0) {
      setErrorMsg('At least one bullet point detail is required.')
      return
    }

    const projectData = {
      title: title.trim(),
      tech_stack,
      start_date: startDate.trim(),
      end_date: endDate.trim(),
      github_url: githubUrl.trim(),
      bullets,
    }

    if (editingProject) {
      updateMutation.mutate({ id: editingProject.id, data: projectData })
    } else {
      addMutation.mutate(projectData)
    }
  }

  const handleDelete = (id: number, title: string) => {
    if (confirm(`Are you sure you want to delete the project "${title}"?`)) {
      deleteMutation.mutate(id)
    }
  }

  // Filtered projects
  const filteredProjects = projects.filter(p => {
    const term = searchTerm.toLowerCase()
    return (
      p.title.toLowerCase().includes(term) ||
      p.tech_stack.some(t => t.toLowerCase().includes(term)) ||
      p.bullets.some(b => b.text.toLowerCase().includes(term))
    )
  })

  if (isLoading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '400px' }}>
        <p style={{ color: 'var(--color-text-secondary)' }}>Loading project repository...</p>
      </div>
    )
  }

  if (error || !resume) {
    return (
      <div className="glass-card" style={{ padding: '40px', textAlign: 'center', maxWidth: '500px', margin: '40px auto' }}>
        <AlertCircle size={40} color="#f59e0b" style={{ marginBottom: '16px' }} />
        <h2 style={{ fontSize: '18px', fontWeight: 600, marginBottom: '8px' }}>No Master Resume Found</h2>
        <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px', marginBottom: '24px' }}>
          Please upload your master resume first to populate the initial project list.
        </p>
      </div>
    )
  }

  return (
    <div className="animate-fade-in-up">
      {/* ── Header & Action ──────────────────────────────────────────────── */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', gap: '16px', flexWrap: 'wrap' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, marginBottom: '6px' }}>Project Bank</h1>
          <p style={{ color: 'var(--color-text-secondary)', fontSize: '14px' }}>
            Manage all your projects here. When tailoring, the system will select the **top 3** matching projects.
          </p>
        </div>
        <button className="btn-brand" style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', padding: '10px 20px', borderRadius: '12px' }} onClick={openAddModal}>
          <Plus size={16} /> Add Custom Project
        </button>
      </div>

      {/* Info Alert */}
      <div className="glass-card" style={{ display: 'flex', gap: '12px', padding: '16px', marginBottom: '24px', background: 'rgba(99,102,241,0.05)', border: '1px solid rgba(99,102,241,0.1)' }}>
        <Info size={20} color="var(--color-brand-primary)" style={{ flexShrink: 0, marginTop: '2px' }} />
        <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', lineHeight: 1.5 }}>
          <strong>How it works:</strong> You can load as many projects as you want into this Project Bank. When you submit a Job Description, our similarity engine compares all projects against the JD requirements and compiles a customized resume using exactly the <strong>three best-suiting projects</strong>.
        </div>
      </div>

      {/* Search Bar */}
      <div style={{ position: 'relative', marginBottom: '24px', maxWidth: '400px' }}>
        <Search size={16} style={{ position: 'absolute', left: '14px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)' }} />
        <input
          type="text"
          placeholder="Search by title, technology, or keywords..."
          value={searchTerm}
          onChange={e => setSearchTerm(e.target.value)}
          style={{
            width: '100%',
            padding: '10px 16px 10px 40px',
            borderRadius: '12px',
            background: 'var(--color-bg-secondary)',
            border: '1px solid var(--color-border)',
            color: 'var(--color-text-primary)',
            fontSize: '14px'
          }}
        />
      </div>

      {/* Projects Grid */}
      {filteredProjects.length === 0 ? (
        <div className="glass-card" style={{ padding: '60px', textAlign: 'center' }}>
          <p style={{ color: 'var(--color-text-secondary)' }}>No projects found matching "{searchTerm}".</p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
          {filteredProjects.map(project => (
            <div key={project.id} className="glass-card" style={{ padding: '24px', display: 'flex', flexDirection: 'column', height: '100%', position: 'relative' }}>
              {/* Card Actions */}
              <div style={{ position: 'absolute', right: '16px', top: '16px', display: 'flex', gap: '8px' }}>
                <button 
                  onClick={() => openEditModal(project)}
                  style={{ background: 'transparent', border: 'none', color: 'var(--color-text-secondary)', cursor: 'pointer', padding: '4px' }}
                  title="Edit Project"
                >
                  <Edit3 size={15} />
                </button>
                <button 
                  onClick={() => handleDelete(project.id, project.title)}
                  style={{ background: 'transparent', border: 'none', color: '#ef4444', cursor: 'pointer', padding: '4px' }}
                  title="Delete Project"
                >
                  <Trash2 size={15} />
                </button>
              </div>

              {/* Title & Dates */}
              <div style={{ marginBottom: '14px', paddingRight: '48px' }}>
                <h3 style={{ fontSize: '16px', fontWeight: 600, color: 'var(--color-text-primary)', marginBottom: '4px' }}>
                  {project.title}
                </h3>
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px', fontSize: '12px', color: 'var(--color-text-secondary)' }}>
                  {project.start_date && (
                    <span style={{ display: 'inline-flex', alignItems: 'center', gap: '4px' }}>
                      <Calendar size={12} /> {project.start_date} - {project.end_date || 'Present'}
                    </span>
                  )}
                  {project.github_url && (
                    <a href={project.github_url} target="_blank" rel="noopener noreferrer" style={{ display: 'inline-flex', alignItems: 'center', gap: '4px', color: 'var(--color-brand-primary)', textDecoration: 'none' }}>
                      <GitFork size={12} /> Link
                    </a>
                  )}
                </div>
              </div>

              {/* Tech Stack Tags */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '16px' }}>
                {project.tech_stack.map((tech, idx) => (
                  <span key={idx} style={{
                    fontSize: '11px',
                    padding: '2px 8px',
                    borderRadius: '6px',
                    background: 'rgba(99,102,241,0.08)',
                    border: '1px solid rgba(99,102,241,0.15)',
                    color: 'var(--color-brand-primary)'
                  }}>
                    {tech}
                  </span>
                ))}
              </div>

              {/* Bullets */}
              <div style={{ flex: 1 }}>
                <h4 style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-text-secondary)', textTransform: 'uppercase', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <FileText size={12} /> Key Details
                </h4>
                <ul style={{ paddingLeft: '16px', fontSize: '13px', color: 'var(--color-text-secondary)', display: 'flex', flexDirection: 'column', gap: '6px', listStyleType: 'disc' }}>
                  {project.bullets.map(b => (
                    <li key={b.id} style={{ lineHeight: '1.4' }}>{b.text}</li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ── Modal Dialog ────────────────────────────────────────────────── */}
      {isModalOpen && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(0,0,0,0.6)', backdropFilter: 'blur(4px)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          zIndex: 1000, padding: '20px'
        }}>
          <div className="glass-card animate-fade-in-up" style={{
            width: '100%', maxWidth: '640px', maxHeight: '90vh', overflowY: 'auto',
            padding: '32px', display: 'flex', flexDirection: 'column', gap: '20px',
            border: '1px solid var(--color-border)'
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '18px', fontWeight: 700 }}>
                {editingProject ? 'Edit Project' : 'Add Custom Project'}
              </h2>
              <button onClick={closeModal} style={{ background: 'transparent', border: 'none', color: 'var(--color-text-secondary)', cursor: 'pointer' }}>
                <X size={20} />
              </button>
            </div>

            {errorMsg && (
              <div style={{ padding: '12px 16px', background: 'rgba(239,68,68,0.1)', border: '1px solid rgba(239,68,68,0.2)', borderRadius: '8px', color: '#ef4444', fontSize: '13px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <AlertCircle size={16} />
                <span>{errorMsg}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              {/* Title */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <label style={{ fontSize: '13px', fontWeight: 600 }}>Project Title *</label>
                <input
                  type="text"
                  placeholder="e.g. InternRecom"
                  value={title}
                  onChange={e => setTitle(e.target.value)}
                  style={{
                    padding: '10px 14px', borderRadius: '8px',
                    background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                    color: 'var(--color-text-primary)'
                  }}
                  required
                />
              </div>

              {/* Tech Stack */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <label style={{ fontSize: '13px', fontWeight: 600 }}>Tech Stack (comma-separated) *</label>
                <input
                  type="text"
                  placeholder="e.g. React, Node.js, Kubernetes, Terraform"
                  value={techStackStr}
                  onChange={e => setTechStackStr(e.target.value)}
                  style={{
                    padding: '10px 14px', borderRadius: '8px',
                    background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                    color: 'var(--color-text-primary)'
                  }}
                />
              </div>

              {/* Dates & Link */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <label style={{ fontSize: '13px', fontWeight: 600 }}>Start Date</label>
                  <input
                    type="text"
                    placeholder="e.g. Oct 2025"
                    value={startDate}
                    onChange={e => setStartDate(e.target.value)}
                    style={{
                      padding: '10px 14px', borderRadius: '8px',
                      background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                      color: 'var(--color-text-primary)'
                    }}
                  />
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                  <label style={{ fontSize: '13px', fontWeight: 600 }}>End Date</label>
                  <input
                    type="text"
                    placeholder="e.g. Apr 2026 (or Present)"
                    value={endDate}
                    onChange={e => setEndDate(e.target.value)}
                    style={{
                      padding: '10px 14px', borderRadius: '8px',
                      background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                      color: 'var(--color-text-primary)'
                    }}
                  />
                </div>
              </div>

              {/* Github URL */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <label style={{ fontSize: '13px', fontWeight: 600 }}>GitHub / Live URL</label>
                <input
                  type="url"
                  placeholder="e.g. https://github.com/nihalsingh/project"
                  value={githubUrl}
                  onChange={e => setGithubUrl(e.target.value)}
                  style={{
                    padding: '10px 14px', borderRadius: '8px',
                    background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                    color: 'var(--color-text-primary)'
                  }}
                />
              </div>

              {/* Bullets */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <label style={{ fontSize: '13px', fontWeight: 600 }}>Factual Details / Bullets (One per line) *</label>
                <textarea
                  placeholder="Designed recommendation algorithm using TF-IDF and cosine similarity.&#10;Deployed containerized frontend using Kubernetes and Terraform."
                  value={bulletsText}
                  onChange={e => setBulletsText(e.target.value)}
                  rows={5}
                  style={{
                    padding: '12px 14px', borderRadius: '8px',
                    background: 'var(--color-bg-secondary)', border: '1px solid var(--color-border)',
                    color: 'var(--color-text-primary)', fontFamily: 'inherit', fontSize: '13px', lineHeight: 1.5
                  }}
                  required
                />
              </div>

              {/* Submit Actions */}
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', marginTop: '8px' }}>
                <button type="button" className="btn-ghost" onClick={closeModal} style={{ padding: '10px 20px' }}>
                  Cancel
                </button>
                <button type="submit" className="btn-brand" style={{ padding: '10px 24px', display: 'inline-flex', alignItems: 'center', gap: '8px', borderRadius: '12px' }} disabled={addMutation.isPending || updateMutation.isPending}>
                  <Save size={16} /> Save Project
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
