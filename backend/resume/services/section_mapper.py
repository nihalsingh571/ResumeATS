"""Section Mapper — saves ParsedResume into Django ORM."""
from __future__ import annotations
import logging
from django.utils import timezone
from resume.models import (
    MasterResume, ResumeTraining, ResumeProject,
    ResumeBullet, ResumeSkill, ResumeEducation, ResumeCertification
)
from .resume_parser import ParsedResume

logger = logging.getLogger(__name__)


def save_parsed_resume(master: MasterResume, parsed: ParsedResume) -> None:
    """
    Persist all sections of a ParsedResume into the database.
    Called once after upload; never re-parses unless user re-uploads.
    """
    # ── Personal Info ────────────────────────────────────────────────────────
    pi = parsed.personal_info
    master.full_name = pi.full_name
    master.location = pi.location
    master.phone = pi.phone
    master.email_address = pi.email
    master.linkedin_url = pi.linkedin_url
    master.github_url = pi.github_url
    master.portfolio_url = pi.portfolio_url

    # ── Training ─────────────────────────────────────────────────────────────
    for t in parsed.trainings:
        training_obj = ResumeTraining.objects.create(
            resume=master,
            title=t.title,
            organization=t.organization,
            tech_stack=t.tech_stack,
            start_date=t.start_date,
            end_date=t.end_date,
            order=t.order,
        )
        for b in t.bullets:
            ResumeBullet.objects.create(
                training=training_obj,
                original_text=b.text,
                order=b.order,
            )

    # ── Projects ─────────────────────────────────────────────────────────────
    for p in parsed.projects:
        project_obj = ResumeProject.objects.create(
            resume=master,
            title=p.title,
            tech_stack=p.tech_stack,
            start_date=p.start_date,
            end_date=p.end_date,
            github_url=p.github_url,
            original_order=p.original_order,
        )
        for b in p.bullets:
            ResumeBullet.objects.create(
                project=project_obj,
                original_text=b.text,
                order=b.order,
            )

    # ── Certifications ───────────────────────────────────────────────────────
    for c in parsed.certifications:
        ResumeCertification.objects.create(
            resume=master,
            name=c.name,
            issuer=c.issuer,
            date=c.date,
            credential_url=c.credential_url,
            order=c.order,
        )

    # ── Skills ───────────────────────────────────────────────────────────────
    for s in parsed.skills:
        ResumeSkill.objects.create(
            resume=master,
            category=s.category_key,
            category_label=s.category_label,
            skills=s.skills,
            original_order=s.original_order,
        )

    # ── Education ────────────────────────────────────────────────────────────
    for e in parsed.education:
        ResumeEducation.objects.create(
            resume=master,
            institution=e.institution,
            degree=e.degree,
            score=e.score,
            year=e.year,
            location=e.location,
            order=e.order,
        )

    master.parsed_at = timezone.now()
    master.parse_status = 'done'
    master.save()
    logger.info(f"Saved parsed resume for {master.user.email}")
