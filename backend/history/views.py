from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from resume_generator.models import GeneratedResume

class HistoryView(APIView):
    permission_classes = (IsAuthenticated,)
    def get(self, request):
        qs = GeneratedResume.objects.filter(user=request.user).order_by('-created_at')
        return Response([{'id':r.id,'role':r.jd.role_title,'company':r.jd.company_name,'created_at':r.created_at,'pdf_available':bool(r.pdf_file)} for r in qs])
