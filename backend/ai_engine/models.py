"""
AI Engine App — Models (ATS Analysis)
"""
from django.db import models
from job_description.models import JobDescription


class ATSAnalysis(models.Model):
    """
    Stores the full ATS scoring breakdown for a generated resume.
    """
    jd = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name='ats_analyses')
    generated_resume = models.OneToOneField(
        'resume_generator.GeneratedResume',
        on_delete=models.CASCADE,
        related_name='ats_analysis'
    )

    # Scores (0–100)
    overall_score = models.FloatField(default=0.0)
    keyword_match_score = models.FloatField(default=0.0)
    semantic_match_score = models.FloatField(default=0.0)
    skill_relevance_score = models.FloatField(default=0.0)
    project_relevance_score = models.FloatField(default=0.0)
    readability_score = models.FloatField(default=0.0)

    # Keyword analysis
    matched_keywords = models.JSONField(default=list)   # ["Docker","Kubernetes"]
    missing_keywords = models.JSONField(default=list)   # keywords in JD but not in resume
    keyword_density = models.FloatField(default=0.0)

    # Project ranking results
    project_ranking = models.JSONField(default=list)
    # e.g. [{"title":"InternRecom","score":0.92,"rank":1}, ...]

    # Suggestions
    suggestions = models.JSONField(default=list)
    # e.g. [{"section":"Projects","issue":"Weak action verb","suggestion":"..."}]

    weak_sections = models.JSONField(default=list)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"ATS Score: {self.overall_score:.1f} — JD: {self.jd.role_title}"
