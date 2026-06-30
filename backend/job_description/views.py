"""
Job Description + AI Engine Views
POST /api/jd/analyze/    — Paste & parse JD, run full AI pipeline
GET  /api/jd/            — List user's JDs
POST /api/generate/      — Generate tailored resume
GET  /api/generate/{id}/ — Get generation result
"""
from __future__ import annotations

import logging
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)


class AnalyzeJDView(APIView):
    """POST /api/jd/analyze/ — Parse job description and run full ATS pipeline."""
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        raw_text = request.data.get('text', '').strip()
        company_name = request.data.get('company_name', '').strip()

        if len(raw_text) < 50:
            return Response({'error': 'Job description is too short (minimum 50 characters).'}, status=400)

        from resume.models import MasterResume
        try:
            master = MasterResume.objects.get(user=request.user, is_active=True)
        except MasterResume.DoesNotExist:
            return Response({'error': 'Please upload your master resume first.'}, status=400)

        # Parse JD
        from job_description.services.jd_parser import parse_jd
        from job_description.models import JobDescription
        parsed_jd = parse_jd(raw_text)

        jd = JobDescription.objects.create(
            user=request.user,
            raw_text=raw_text,
            company_name=company_name,
            role_title=parsed_jd.role_title,
            required_skills=parsed_jd.required_skills,
            preferred_skills=parsed_jd.preferred_skills,
            tech_keywords=parsed_jd.tech_keywords,
            programming_languages=parsed_jd.programming_languages,
            frameworks=parsed_jd.frameworks,
            cloud_platforms=parsed_jd.cloud_platforms,
            databases=parsed_jd.databases,
            devops_tools=parsed_jd.devops_tools,
            soft_skills=parsed_jd.soft_skills,
            action_verbs=parsed_jd.action_verbs,
            ats_keywords=parsed_jd.ats_keywords,
            experience_level=parsed_jd.experience_level,
            responsibilities=parsed_jd.responsibilities,
        )

        # Run similarity engine
        from ai_engine.services.similarity_engine import compute_full_similarity
        similarity = compute_full_similarity(master, jd)

        # Save JD embedding
        from ai_engine.services import embedding_service as emb
        jd_text = f"{jd.role_title} {' '.join(jd.ats_keywords)}"
        jd.embedding = emb.vector_to_bytes(emb.encode(jd_text))
        jd.save()

        # ATS scoring
        from ai_engine.services.ats_engine import calculate_ats_score
        ats = calculate_ats_score(master, jd, similarity)

        return Response({
            'jd_id': jd.id,
            'role_title': jd.role_title,
            'company_name': jd.company_name,
            'ats_preview': {
                'overall_score': ats.overall,
                'keyword_match': ats.keyword_match,
                'semantic_match': ats.semantic_match,
                'skill_relevance': ats.skill_relevance,
                'project_relevance': ats.project_relevance,
                'matched_keywords': ats.matched_keywords[:15],
                'missing_keywords': ats.missing_keywords[:15],
                'project_ranking': ats.project_ranking,
                'suggestions': ats.suggestions,
                'weak_sections': ats.weak_sections,
            },
            'tech_keywords': jd.tech_keywords,
            'required_skills': jd.required_skills,
        })


class JDListView(APIView):
    """GET /api/jd/ — List all JDs for the current user."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        from job_description.models import JobDescription
        jds = JobDescription.objects.filter(user=request.user).order_by('-created_at')[:20]
        return Response([
            {
                'id': jd.id,
                'role_title': jd.role_title,
                'company_name': jd.company_name,
                'created_at': jd.created_at,
                'tech_keywords': jd.tech_keywords[:8],
            }
            for jd in jds
        ])
