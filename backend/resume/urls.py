from django.urls import path
from .views import ResumeUploadView, ResumeDetailView, ProjectCreateView, ProjectDetailView

urlpatterns = [
    path('upload/', ResumeUploadView.as_view(), name='resume-upload'),
    path('projects/', ProjectCreateView.as_view(), name='project-create'),
    path('projects/<int:pk>/', ProjectDetailView.as_view(), name='project-detail'),
    path('',        ResumeDetailView.as_view(), name='resume-detail'),
]
