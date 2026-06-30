"""
DOCX Generator
==============
Generates a tailored DOCX resume by assembling sections from the master resume
with AI-chosen project order, optimized bullets, and reordered skills.

Strategy:
  - Uses python-docx to build a clean, formatted DOCX
  - Preserves the exact visual style of Nihal's CV:
      • Name bold centered, location centered, contact row centered
      • Section headers bold with horizontal rule line
      • Project titles as hyperlinks (bold)
      • Bullet points with '•' prefix
      • Dates right-aligned
  - If user uploaded a DOCX, we use that as the base template
  - If only PDF uploaded, we generate a matching DOCX from scratch

Section order is fixed: Training → Projects → Certifications → Skills → Education
"""
from __future__ import annotations

import io
import logging
import os
from typing import Optional

logger = logging.getLogger(__name__)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _add_horizontal_rule(doc):
    """Add a horizontal line under a section heading using a paragraph border."""
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from lxml import etree

    p = doc.add_paragraph()
    p.paragraph_format.space_before = 0
    p.paragraph_format.space_after = 0
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), '000000')
    pBdr.append(bottom)
    pPr.append(pBdr)
    return p


def _add_section_header(doc, title: str):
    """Add a bold section header with an HR line below it."""
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(title)
    run.bold = True
    run.font.size = Pt(13)
    _add_horizontal_rule(doc)


def _add_date_line_paragraph(doc, left_text: str, right_text: str, bold_left: bool = False):
    """Add a paragraph with left text and right-aligned date using tab stop."""
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)

    # Add tab stop at right margin
    pPr = p._p.get_or_add_pPr()
    tabs = OxmlElement('w:tabs')
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right')
    tab.set(qn('w:pos'), '9360')  # ~6.5 inches
    tabs.append(tab)
    pPr.append(tabs)

    run_left = p.add_run(left_text)
    run_left.bold = bold_left
    run_left.font.size = Pt(11)

    p.add_run('\t')

    run_right = p.add_run(right_text)
    run_right.font.size = Pt(11)

    return p


def _add_bullet(doc, text: str):
    """Add a bullet point paragraph."""
    from docx.shared import Pt, Inches

    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.left_indent = Inches(0.25)

    run = p.add_run(text)
    run.font.size = Pt(10.5)
    return p


# ─── Section Builders ────────────────────────────────────────────────────────

def _build_header(doc, master_resume):
    """Build the name + contact header block."""
    from docx.shared import Pt
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    # Name
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_after = Pt(2)
    run = p_name.add_run(master_resume.full_name)
    run.bold = True
    run.font.size = Pt(16)

    # Location
    p_loc = doc.add_paragraph()
    p_loc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_loc.paragraph_format.space_after = Pt(2)
    run = p_loc.add_run(master_resume.location)
    run.font.size = Pt(11)

    # Contact row
    p_contact = doc.add_paragraph()
    p_contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_contact.paragraph_format.space_after = Pt(6)

    contact_parts = []
    if master_resume.phone:
        contact_parts.append(f"📞 {master_resume.phone}")
    if master_resume.email_address:
        contact_parts.append(master_resume.email_address)
    if master_resume.linkedin_url:
        contact_parts.append(master_resume.linkedin_url)
    if master_resume.github_url:
        contact_parts.append(master_resume.github_url)

    run = p_contact.add_run("   ".join(contact_parts))
    run.font.size = Pt(10)


def _build_training_section(doc, master_resume):
    """Build the Training section (always immutable)."""
    from docx.shared import Pt

    trainings = master_resume.trainings.all().order_by('order')
    if not trainings:
        return

    _add_section_header(doc, "Training")

    for training in trainings:
        date_str = f"{training.start_date} - {training.end_date}" if training.start_date else ""
        title_str = training.title

        _add_date_line_paragraph(doc, title_str, date_str, bold_left=False)

        if training.organization:
            p_org = doc.add_paragraph()
            p_org.paragraph_format.space_after = Pt(1)
            run = p_org.add_run(training.organization)
            run.italic = True
            run.font.size = Pt(10.5)

        for bullet in training.bullets.all().order_by('order'):
            _add_bullet(doc, bullet.original_text)


def _build_projects_section(doc, generated_resume, optimized_bullets: dict, project_order: list[str]):
    """
    Build the Projects section with AI-chosen order and optimized bullets.

    Args:
        generated_resume: GeneratedResume instance.
        optimized_bullets: {bullet_id: optimized_text}
        project_order: List of project titles in AI-chosen order.
    """
    from docx.shared import Pt
    from resume.models import ResumeProject

    master = generated_resume.master_resume
    _add_section_header(doc, "Projects")

    # Build dict of projects by title
    projects_by_title = {
        p.title: p for p in ResumeProject.objects.filter(resume=master)
    }

    # Render in AI-chosen order; fall back to original order for unlisted projects
    ordered_projects = [
        projects_by_title[title]
        for title in project_order
        if title in projects_by_title
    ]
    # Append any remaining projects not in order list
    ordered_projects += [
        p for p in master.projects.all().order_by('original_order')
        if p.title not in project_order
    ]
    
    # Enforce limit of exactly the top 3 most relevant projects
    ordered_projects = ordered_projects[:3]

    for project in ordered_projects:
        tech_str = ', '.join(project.tech_stack) if project.tech_stack else ''
        date_str = f"{project.start_date} - {project.end_date}" if project.start_date else ""
        header = f"{project.title} / {tech_str}" if tech_str else project.title

        _add_date_line_paragraph(doc, header, date_str, bold_left=True)

        for bullet in project.bullets.all().order_by('order'):
            bullet_text = optimized_bullets.get(str(bullet.id), bullet.original_text)
            _add_bullet(doc, bullet_text)


def _build_certifications_section(doc, master_resume):
    """Build the Certificates / Certifications section (immutable)."""
    certs = master_resume.certifications.all().order_by('order')
    if not certs:
        return

    _add_section_header(doc, "Certificates / Certifications")

    for cert in certs:
        cert_str = f"{cert.name} - {cert.issuer}" if cert.issuer else cert.name
        _add_date_line_paragraph(doc, cert_str, cert.date, bold_left=True)


def _build_skills_section(doc, skill_order: dict):
    """
    Build the Skills section with AI-reordered skills.

    Args:
        skill_order: {'languages': {'label':'Languages', 'skills':['Java']}, ...}
    """
    from docx.shared import Pt

    if not skill_order:
        return

    _add_section_header(doc, "Skills")

    for category_key, data in skill_order.items():
        label = data.get('label', category_key.title())
        skills_list = data.get('skills', [])
        skills_str = ', '.join(skills_list)

        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        run_label = p.add_run(f"{label}: ")
        run_label.bold = True
        run_label.font.size = Pt(11)
        run_skills = p.add_run(skills_str)
        run_skills.font.size = Pt(11)


def _build_education_section(doc, master_resume):
    """Build the Education section (immutable)."""
    from docx.shared import Pt

    education = master_resume.education.all().order_by('order')
    if not education:
        return

    _add_section_header(doc, "Education")

    for edu in education:
        year_location = f"{edu.year}    {edu.location}".strip()
        _add_date_line_paragraph(doc, edu.institution, year_location, bold_left=True)

        if edu.degree:
            p_degree = doc.add_paragraph()
            p_degree.paragraph_format.space_after = Pt(1)
            run = p_degree.add_run(f"{edu.degree}{' — ' + edu.score if edu.score else ''}")
            run.italic = True
            run.font.size = Pt(10.5)


# ─── Main Generator ──────────────────────────────────────────────────────────

def generate_docx(generated_resume) -> bytes:
    """
    Generate the full tailored DOCX for a GeneratedResume.

    Returns:
        DOCX file as bytes, ready to save to disk.
    """
    from docx import Document
    from docx.shared import Inches, Pt

    doc = Document()

    # ── Page Margins ──────────────────────────────────────────────────────────
    section = doc.sections[0]
    section.top_margin = Inches(0.6)
    section.bottom_margin = Inches(0.6)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    # ── Default font ─────────────────────────────────────────────────────────
    from docx.shared import RGBColor
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)

    master = generated_resume.master_resume
    optimized_bullets = generated_resume.optimized_bullets or {}
    project_order = generated_resume.project_order or []
    skill_order = generated_resume.skill_order or {}

    # ── Build Sections in fixed order ────────────────────────────────────────
    _build_header(doc, master)
    _build_training_section(doc, master)
    _build_projects_section(doc, generated_resume, optimized_bullets, project_order)
    _build_certifications_section(doc, master)
    _build_skills_section(doc, skill_order)
    _build_education_section(doc, master)

    # ── Serialize to bytes ────────────────────────────────────────────────────
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()
