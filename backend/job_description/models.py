"""
Job Description App — Models
"""
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class JobDescription(models.Model):
    """
    Stores a raw job description and all its parsed fields.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='job_descriptions')

    # Raw input
    raw_text = models.TextField()
    company_name = models.CharField(max_length=200, blank=True)
    role_title = models.CharField(max_length=200, blank=True)

    # Parsed fields (populated by jd_parser.py)
    required_skills = models.JSONField(default=list)     # ["Python","Docker","K8s"]
    preferred_skills = models.JSONField(default=list)
    tech_keywords = models.JSONField(default=list)       # all tech terms found
    programming_languages = models.JSONField(default=list)
    frameworks = models.JSONField(default=list)
    cloud_platforms = models.JSONField(default=list)
    databases = models.JSONField(default=list)
    devops_tools = models.JSONField(default=list)
    soft_skills = models.JSONField(default=list)
    action_verbs = models.JSONField(default=list)
    ats_keywords = models.JSONField(default=list)        # full ATS keyword list
    experience_level = models.CharField(max_length=100, blank=True)  # "2-3 years"
    responsibilities = models.JSONField(default=list)

    # Embedding (cached)
    embedding = models.BinaryField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.role_title} @ {self.company_name} ({self.created_at.date()})"
