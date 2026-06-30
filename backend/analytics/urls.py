from django.urls import path
from .views import ATSDashboardView
urlpatterns = [path('<int:pk>/', ATSDashboardView.as_view(), name='ats-dashboard')]
