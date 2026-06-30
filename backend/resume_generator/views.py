"""Resume Generator Views — Download endpoints."""
import os
from django.http import FileResponse, Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from .models import GeneratedResume


class DownloadDOCXView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request, pk):
        try:
            gen = GeneratedResume.objects.get(id=pk, user=request.user)
        except GeneratedResume.DoesNotExist:
            raise Http404
        if not gen.docx_file:
            return Response({'error': 'DOCX not yet generated.'}, status=404)
        response = FileResponse(gen.docx_file.open('rb'), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        response['Content-Disposition'] = f'attachment; filename="tailored_resume_{pk}.docx"'
        return response


class DownloadPDFView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request, pk):
        try:
            gen = GeneratedResume.objects.get(id=pk, user=request.user)
        except GeneratedResume.DoesNotExist:
            raise Http404
        if not gen.pdf_file:
            from resume_generator.services.pdf_converter import get_pdf_unavailable_message
            return Response(get_pdf_unavailable_message(), status=503)
        response = FileResponse(gen.pdf_file.open('rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="tailored_resume_{pk}.pdf"'
        return response


class HistoryListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        resumes = GeneratedResume.objects.filter(user=request.user).order_by('-created_at')
        return Response([
            {
                'id': r.id,
                'role': r.jd.role_title,
                'company': r.jd.company_name,
                'status': r.status,
                'pdf_available': bool(r.pdf_file),
                'created_at': r.created_at,
                'ats_score': r.ats_analysis.overall_score if hasattr(r, 'ats_analysis') else None,
            }
            for r in resumes
        ])

    def delete(self, request, pk):
        try:
            gen = GeneratedResume.objects.get(id=pk, user=request.user)
            gen.delete()
            return Response({'message': 'Deleted.'})
        except GeneratedResume.DoesNotExist:
            raise Http404
