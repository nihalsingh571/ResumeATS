"""
Resume Generator App — Models
"""
import os
from django.db import models
from django.contrib.auth import get_user_model
from resume.models import MasterResume
from job_description.models import JobDescription

User = get_user_model()


def generated_resume_path(instance, filename):
    return f'generated/user_{instance.user.id}/{filename}'


class GeneratedResume(models.Model):
    """
    A tailored resume produced for a specific Job Description.
    Stores the AI's choices (bullet texts, ordering) and output file paths.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='generated_resumes')
    master_resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE)
    jd = models.ForeignKey(JobDescription, on_delete=models.CASCADE)

    # AI decisions (stored so we can regenerate without re-running AI)
    project_order = models.JSONField(default=list)
    # e.g. ["InternRecom", "E-Commerce", "AI Resume Intelligence Systemi"]

    skill_order = models.JSONField(default=dict)
    # e.g. {"languages":["Java"], "tools":["Docker","Kubernetes","AWS",...]}

    optimized_bullets = models.JSONField(default=dict)
    # e.g. {str(bullet_id): "rewritten bullet text"}

    # Output files
    docx_file = models.FileField(upload_to=generated_resume_path, null=True, blank=True)
    pdf_file = models.FileField(upload_to=generated_resume_path, null=True, blank=True)

    # Generation status
    status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('generating', 'Generating'),
                 ('done', 'Done'), ('error', 'Error')],
        default='pending'
    )
    error_message = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Resume for {self.jd.role_title} @ {self.jd.company_name} (v{self.version})"


class ResumeVersion(models.Model):
    """
    Historical snapshot of a GeneratedResume state.
    Allows rollback and comparison.
    """
    generated_resume = models.ForeignKey(
        GeneratedResume, on_delete=models.CASCADE, related_name='versions'
    )
    version_number = models.PositiveIntegerField()
    snapshot = models.JSONField()   # full JSON snapshot of the GeneratedResume state
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ['version_number']

    def __str__(self):
        return f"Version {self.version_number} of {self.generated_resume}"
