from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import UserSettings

class SettingsView(APIView):
    permission_classes = (IsAuthenticated,)
    def get(self, request):
        s, _ = UserSettings.objects.get_or_create(user=request.user)
        return Response({'ollama_url':s.ollama_base_url,'preferred_model':s.preferred_model,'theme':s.theme})
    def put(self, request):
        s, _ = UserSettings.objects.get_or_create(user=request.user)
        for field in ['ollama_base_url','preferred_model','theme']:
            if field in request.data: setattr(s, field, request.data[field])
        s.save()
        return Response({'message':'Settings updated.'})
