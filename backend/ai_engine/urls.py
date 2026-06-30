from django.urls import path
from .views import GenerateResumeView, GeneratedResumeDetailView, OllamaStatusView

urlpatterns = [
    path('',              GenerateResumeView.as_view(),        name='generate-resume'),
    path('<int:pk>/',     GeneratedResumeDetailView.as_view(), name='generate-detail'),
    path('ollama/',       OllamaStatusView.as_view(),          name='ollama-status'),
]
