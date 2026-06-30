from django.urls import path
from .views import AnalyzeJDView, JDListView

urlpatterns = [
    path('analyze/', AnalyzeJDView.as_view(), name='jd-analyze'),
    path('',         JDListView.as_view(),    name='jd-list'),
]
