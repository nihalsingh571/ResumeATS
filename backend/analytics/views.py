"""Analytics, History, and Settings stub views."""
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response


# ── Analytics ────────────────────────────────────────────────────────────────
class ATSDashboardView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request, pk):
        from ai_engine.models import ATSAnalysis
        from resume_generator.models import GeneratedResume
        try:
            gen = GeneratedResume.objects.get(id=pk, user=request.user)
            ats = gen.ats_analysis
        except (GeneratedResume.DoesNotExist, ATSAnalysis.DoesNotExist):
            return Response({'error': 'Not found.'}, status=404)

        return Response({
            'overall_score': ats.overall_score,
            'keyword_match': ats.keyword_match_score,
            'semantic_match': ats.semantic_match_score,
            'skill_relevance': ats.skill_relevance_score,
            'project_relevance': ats.project_relevance_score,
            'readability': ats.readability_score,
            'matched_keywords': ats.matched_keywords,
            'missing_keywords': ats.missing_keywords,
            'keyword_density': ats.keyword_density,
            'project_ranking': ats.project_ranking,
            'suggestions': ats.suggestions,
            'weak_sections': ats.weak_sections,
        })
