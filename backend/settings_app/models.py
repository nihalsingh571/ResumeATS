"""
Settings App — User preference storage.
"""
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='settings')
    ollama_base_url = models.CharField(max_length=200, default='http://localhost:11434')
    preferred_model = models.CharField(max_length=100, default='qwen2.5:8b-instruct')
    # ATS weight configuration (must sum to 100)
    weight_keyword_match = models.FloatField(default=30.0)
    weight_semantic_match = models.FloatField(default=30.0)
    weight_skill_relevance = models.FloatField(default=20.0)
    weight_project_relevance = models.FloatField(default=20.0)
    # Output preferences
    target_pages = models.PositiveIntegerField(default=1)
    theme = models.CharField(max_length=10, default='dark')

    def __str__(self):
        return f"Settings for {self.user.email}"
