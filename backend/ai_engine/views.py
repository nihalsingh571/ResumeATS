"""
AI Engine Views
POST /api/generate/         — Trigger tailored resume generation
GET  /api/generate/{id}/    — Get generation result + ATS details
GET  /api/generate/ollama/  — Check Ollama status
"""
from __future__ import annotations

import logging
import os
from django.core.files.base import ContentFile
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class OllamaStatusView(APIView):
    """GET /api/generate/ollama/ — Check Ollama availability."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        from ai_engine.services.ollama_service import (
            is_ollama_running, get_available_model, get_installation_instructions
        )
        running = is_ollama_running()
        model = get_available_model() if running else None

        if not running or not model:
            return Response({
                'available': False,
                **get_installation_instructions()
            })

        return Response({'available': True, 'model': model})


class GenerateResumeView(APIView):
    """
    POST /api/generate/
    Body: { "jd_id": 123 }
    Runs bullet selection, optimization, validation, then DOCX+PDF generation.
    """
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        jd_id = request.data.get('jd_id')
        if not jd_id:
            return Response({'error': 'jd_id is required.'}, status=400)

        from resume.models import MasterResume
        from job_description.models import JobDescription
        from resume_generator.models import GeneratedResume

        try:
            master = MasterResume.objects.get(user=request.user, is_active=True)
            jd = JobDescription.objects.get(id=jd_id, user=request.user)
        except (MasterResume.DoesNotExist, JobDescription.DoesNotExist) as exc:
            return Response({'error': str(exc)}, status=404)

        # ── Step 1: Similarity ────────────────────────────────────────────────
        from ai_engine.services.similarity_engine import compute_full_similarity, rank_projects
        similarity = compute_full_similarity(master, jd)

        # ── Step 2: Project ordering ──────────────────────────────────────────
        project_order = [ps.title for ps in similarity.project_scores]

        # ── Step 3: Bullet selection & optimization ───────────────────────────
        from ai_engine.services.bullet_optimizer import (
            select_best_bullets, optimize_all_bullets_for_project, reorder_skills
        )
        from resume.models import ResumeProject

        all_optimized_bullets: dict = {}
        for project in ResumeProject.objects.filter(resume=master):
            selected = select_best_bullets(project, similarity.bullet_scores, max_bullets=4)
            optimized = optimize_all_bullets_for_project(project, selected, jd, similarity.bullet_scores)
            all_optimized_bullets.update(optimized)

        # ── Step 4: Skill reordering ──────────────────────────────────────────
        skill_order = reorder_skills(master, jd)

        # ── Step 5: Create GeneratedResume record ─────────────────────────────
        gen_resume = GeneratedResume.objects.create(
            user=request.user,
            master_resume=master,
            jd=jd,
            project_order=project_order,
            skill_order=skill_order,
            optimized_bullets={str(k): v for k, v in all_optimized_bullets.items()},
            status='generating',
        )

        # ── Step 6: Validate before generating files ──────────────────────────
        from ai_engine.services.validation_engine import validate_generated_resume
        is_valid, violations = validate_generated_resume(gen_resume, master)
        if not is_valid:
            logger.warning(f"Validation failed for GeneratedResume {gen_resume.id}: {violations}")
            # Reset optimized bullets to originals for failed entries
            from resume.models import ResumeBullet
            for bullet_id_str in list(gen_resume.optimized_bullets.keys()):
                try:
                    bullet = ResumeBullet.objects.get(id=int(bullet_id_str))
                    gen_resume.optimized_bullets[bullet_id_str] = bullet.original_text
                except ResumeBullet.DoesNotExist:
                    pass
            gen_resume.save()

        # ── Step 7: Generate DOCX ─────────────────────────────────────────────
        from resume_generator.services.docx_generator import generate_docx
        docx_bytes = generate_docx(gen_resume)
        filename_base = f"resume_{jd.role_title.replace(' ', '_')}_{gen_resume.id}"
        gen_resume.docx_file.save(f"{filename_base}.docx", ContentFile(docx_bytes), save=False)

        # ── Step 8: Generate PDF ──────────────────────────────────────────────
        from resume_generator.services.pdf_converter import docx_bytes_to_pdf, is_pdf_available
        pdf_bytes = docx_bytes_to_pdf(docx_bytes) if is_pdf_available() else None
        if pdf_bytes:
            gen_resume.pdf_file.save(f"{filename_base}.pdf", ContentFile(pdf_bytes), save=False)

        # ── Step 9: ATS Analysis ──────────────────────────────────────────────
        from ai_engine.services.ats_engine import calculate_ats_score
        from ai_engine.models import ATSAnalysis
        ats = calculate_ats_score(master, jd, similarity)

        gen_resume.status = 'done'
        gen_resume.save()

        ats_record = ATSAnalysis.objects.create(
            jd=jd,
            generated_resume=gen_resume,
            overall_score=ats.overall,
            keyword_match_score=ats.keyword_match,
            semantic_match_score=ats.semantic_match,
            skill_relevance_score=ats.skill_relevance,
            project_relevance_score=ats.project_relevance,
            readability_score=ats.readability,
            matched_keywords=ats.matched_keywords,
            missing_keywords=ats.missing_keywords,
            keyword_density=ats.keyword_density,
            project_ranking=ats.project_ranking,
            suggestions=ats.suggestions,
            weak_sections=ats.weak_sections,
        )

        return Response({
            'generated_resume_id': gen_resume.id,
            'status': 'done',
            'pdf_available': pdf_bytes is not None,
            'validation_passed': is_valid,
            'ats': {
                'overall_score': ats.overall,
                'keyword_match': ats.keyword_match,
                'semantic_match': ats.semantic_match,
                'project_ranking': ats.project_ranking,
                'matched_keywords': ats.matched_keywords,
                'missing_keywords': ats.missing_keywords,
                'suggestions': ats.suggestions,
            }
        }, status=201)


class GeneratedResumeDetailView(APIView):
    """GET /api/generate/{id}/ — Get generation result."""
    permission_classes = (IsAuthenticated,)

    def get(self, request, pk):
        from resume_generator.models import GeneratedResume
        try:
            gen = GeneratedResume.objects.get(id=pk, user=request.user)
        except GeneratedResume.DoesNotExist:
            return Response({'error': 'Not found.'}, status=404)

        ats = getattr(gen, 'ats_analysis', None)

        return Response({
            'id': gen.id,
            'status': gen.status,
            'jd_role': gen.jd.role_title,
            'company': gen.jd.company_name,
            'project_order': gen.project_order,
            'skill_order': gen.skill_order,
            'pdf_available': bool(gen.pdf_file),
            'created_at': gen.created_at,
            'ats': {
                'overall_score': ats.overall_score if ats else None,
                'matched_keywords': ats.matched_keywords if ats else [],
                'missing_keywords': ats.missing_keywords if ats else [],
                'project_ranking': ats.project_ranking if ats else [],
                'suggestions': ats.suggestions if ats else [],
            } if ats else None,
        })
