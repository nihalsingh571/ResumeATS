from django.urls import path
from .views import DownloadDOCXView, DownloadPDFView, HistoryListView

urlpatterns = [
    path('<int:pk>/download/docx/', DownloadDOCXView.as_view(), name='download-docx'),
    path('<int:pk>/download/pdf/',  DownloadPDFView.as_view(),  name='download-pdf'),
]
