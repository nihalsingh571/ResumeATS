"""core URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/',     include('accounts.urls')),
    path('api/resume/',   include('resume.urls')),
    path('api/jd/',       include('job_description.urls')),
    path('api/generate/', include('ai_engine.urls')),
    path('api/output/',   include('resume_generator.urls')),
    path('api/analytics/',include('analytics.urls')),
    path('api/history/',  include('history.urls')),
    path('api/settings/', include('settings_app.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
