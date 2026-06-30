"""
Resume App — Views
POST /api/resume/upload/    — Upload and parse master resume
GET  /api/resume/           — Get parsed resume data
"""
from __future__ import annotations

import os
import logging
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MasterResume, ResumeProject, ResumeSkill, ResumeEducation, ResumeCertification, ResumeTraining
from .services.resume_parser import parse_resume
from .services.section_mapper import save_parsed_resume

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {'.pdf', '.docx'}
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB


class ResumeUploadView(APIView):
    """POST /api/resume/upload/ — Upload and parse the master resume."""
    permission_classes = (IsAuthenticated,)
    parser_classes = (MultiPartParser,)

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response({'error': 'No file uploaded.'}, status=400)

        ext = os.path.splitext(file.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            return Response({'error': f'Invalid file type: {ext}. Only PDF and DOCX are allowed.'}, status=400)

        if file.size > MAX_SIZE_BYTES:
            return Response({'error': 'File too large. Maximum size is 10MB.'}, status=400)

        # Deactivate any existing active resume
        MasterResume.objects.filter(user=request.user, is_active=True).update(is_active=False)

        # Create new master resume record
        master = MasterResume.objects.create(
            user=request.user,
            original_filename=file.name,
            file=file,
            file_type=ext.lstrip('.'),
            parse_status='processing',
        )

        try:
            file_bytes = file.read() if hasattr(file, 'read') else open(master.file.path, 'rb').read()
            # Re-read from saved file if needed
            if not file_bytes:
                with open(master.file.path, 'rb') as f:
                    file_bytes = f.read()

            parsed = parse_resume(file_bytes, master.file_type)
            save_parsed_resume(master, parsed)

            return Response({
                'id': master.id,
                'message': 'Resume uploaded and parsed successfully.',
                'summary': {
                    'name': master.full_name,
                    'trainings': master.trainings.count(),
                    'projects': master.projects.count(),
                    'certifications': master.certifications.count(),
                    'skill_categories': master.skills.count(),
                    'education': master.education.count(),
                }
            }, status=201)

        except Exception as exc:
            logger.error(f"Resume parsing failed: {exc}", exc_info=True)
            master.parse_status = 'error'
            master.parse_error = str(exc)
            master.save()
            return Response({'error': f'Failed to parse resume: {str(exc)}'}, status=500)


class ResumeDetailView(APIView):
    """GET /api/resume/ — Return the active parsed master resume."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        try:
            master = MasterResume.objects.get(user=request.user, is_active=True)
        except MasterResume.DoesNotExist:
            return Response({'error': 'No active resume found. Please upload your resume first.'}, status=404)

        projects = [
            {
                'id': p.id,
                'title': p.title,
                'tech_stack': p.tech_stack,
                'start_date': p.start_date,
                'end_date': p.end_date,
                'original_order': p.original_order,
                'bullets': [
                    {'id': b.id, 'text': b.original_text, 'order': b.order}
                    for b in p.bullets.all().order_by('order')
                ]
            }
            for p in master.projects.all().order_by('original_order')
        ]

        trainings = [
            {
                'id': t.id,
                'title': t.title,
                'organization': t.organization,
                'start_date': t.start_date,
                'end_date': t.end_date,
                'bullets': [
                    {'id': b.id, 'text': b.original_text}
                    for b in t.bullets.all().order_by('order')
                ]
            }
            for t in master.trainings.all().order_by('order')
        ]

        skills = [
            {'category': s.category, 'label': s.category_label, 'skills': s.skills}
            for s in master.skills.all().order_by('original_order')
        ]

        education = [
            {
                'institution': e.institution, 'degree': e.degree,
                'score': e.score, 'year': e.year, 'location': e.location
            }
            for e in master.education.all().order_by('order')
        ]

        certifications = [
            {
                'name': c.name, 'issuer': c.issuer,
                'date': c.date, 'url': c.credential_url
            }
            for c in master.certifications.all().order_by('order')
        ]

        return Response({
            'id': master.id,
            'personal_info': {
                'name': master.full_name,
                'location': master.location,
                'phone': master.phone,
                'email': master.email_address,
                'linkedin': master.linkedin_url,
                'github': master.github_url,
            },
            'trainings': trainings,
            'projects': projects,
            'certifications': certifications,
            'skills': skills,
            'education': education,
            'parse_status': master.parse_status,
            'parsed_at': master.parsed_at,
        })


class ProjectCreateView(APIView):
    """POST /api/resume/projects/ — Add a new project to the active master resume."""
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        try:
            master = MasterResume.objects.get(user=request.user, is_active=True)
        except MasterResume.DoesNotExist:
            return Response({'error': 'No active resume found. Please upload a resume first.'}, status=404)

        title = request.data.get('title')
        tech_stack = request.data.get('tech_stack', [])
        start_date = request.data.get('start_date', '')
        end_date = request.data.get('end_date', '')
        github_url = request.data.get('github_url', '')
        bullets = request.data.get('bullets', [])  # list of strings

        if not title:
            return Response({'error': 'Title is required.'}, status=400)

        # Get max original_order to append at the end
        max_order = master.projects.all().aggregate(models.Max('original_order'))['original_order__max'] or 0
        
        project = ResumeProject.objects.create(
            resume=master,
            title=title,
            tech_stack=tech_stack,
            start_date=start_date,
            end_date=end_date,
            github_url=github_url,
            original_order=max_order + 1
        )

        for i, text in enumerate(bullets):
            ResumeBullet.objects.create(
                project=project,
                original_text=text,
                order=i
            )

        return Response({
            'id': project.id,
            'title': project.title,
            'tech_stack': project.tech_stack,
            'start_date': project.start_date,
            'end_date': project.end_date,
            'github_url': project.github_url,
            'bullets': [{'id': b.id, 'text': b.original_text, 'order': b.order} for b in project.bullets.all().order_by('order')]
        }, status=201)


class ProjectDetailView(APIView):
    """
    PUT /api/resume/projects/<id>/ — Update a project.
    DELETE /api/resume/projects/<id>/ — Delete a project.
    """
    permission_classes = (IsAuthenticated,)

    def put(self, request, pk):
        try:
            project = ResumeProject.objects.get(id=pk, resume__user=request.user)
        except ResumeProject.DoesNotExist:
            return Response({'error': 'Project not found.'}, status=404)

        title = request.data.get('title')
        tech_stack = request.data.get('tech_stack')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')
        github_url = request.data.get('github_url')
        bullets = request.data.get('bullets')  # list of strings or dicts

        if title is not None:
            project.title = title
        if tech_stack is not None:
            project.tech_stack = tech_stack
        if start_date is not None:
            project.start_date = start_date
        if end_date is not None:
            project.end_date = end_date
        if github_url is not None:
            project.github_url = github_url

        # Invalidate cached embedding since content has changed
        project.embedding = None
        project.save()

        if bullets is not None:
            # Delete old bullets and replace with new ones
            project.bullets.all().delete()
            for i, item in enumerate(bullets):
                text = item if isinstance(item, str) else item.get('text', '')
                ResumeBullet.objects.create(
                    project=project,
                    original_text=text,
                    order=i
                )

        return Response({
            'id': project.id,
            'title': project.title,
            'tech_stack': project.tech_stack,
            'start_date': project.start_date,
            'end_date': project.end_date,
            'github_url': project.github_url,
            'bullets': [{'id': b.id, 'text': b.original_text, 'order': b.order} for b in project.bullets.all().order_by('order')]
        })

    def delete(self, request, pk):
        try:
            project = ResumeProject.objects.get(id=pk, resume__user=request.user)
        except ResumeProject.DoesNotExist:
            return Response({'error': 'Project not found.'}, status=404)

        project.delete()
        return Response({'message': 'Project deleted successfully.'})
