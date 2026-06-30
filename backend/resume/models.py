"""
Resume App — All ORM Models

Section order matches Nihal's actual CV:
  Training → Projects → Certifications → Skills → Education

IMMUTABILITY RULES (enforced in validation_engine.py):
  - ResumeTraining:      all fields READ-ONLY after parse
  - ResumeCertification: all fields READ-ONLY after parse
  - ResumeEducation:     all fields READ-ONLY after parse
  - ResumeProject.title: READ-ONLY
  - ResumeProject.tech_stack: READ-ONLY
  - ResumeProject.start_date / end_date: READ-ONLY
  - ResumeBullet.original_text: READ-ONLY
  - ResumeSkill: READ-ONLY (category + skill names), only ORDER is AI-editable
"""
import os
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


def resume_upload_path(instance, filename):
    return f'resumes/user_{instance.user.id}/{filename}'


class MasterResume(models.Model):
    """
    The one master resume per user.
    Parsed once; all tailored resumes derive from this.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='master_resumes')
    original_filename = models.CharField(max_length=255)
    file = models.FileField(upload_to=resume_upload_path)
    file_type = models.CharField(max_length=10)  # 'pdf' or 'docx'
    is_active = models.BooleanField(default=True)  # only one active per user
    parsed_at = models.DateTimeField(null=True, blank=True)
    parse_status = models.CharField(
        max_length=20,
        choices=[('pending', 'Pending'), ('processing', 'Processing'),
                 ('done', 'Done'), ('error', 'Error')],
        default='pending'
    )
    parse_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # ── Personal Info (extracted from CV header) ──
    full_name = models.CharField(max_length=200, blank=True)
    location = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email_address = models.EmailField(blank=True)
    linkedin_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)
    portfolio_url = models.URLField(blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} — {self.original_filename}"


class ResumeTraining(models.Model):
    """
    Training section entries (e.g., DSA @ GeeksForGeeks).
    IMMUTABLE after parse.
    """
    resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE, related_name='trainings')
    title = models.CharField(max_length=500)        # "DSA – Summer Internship Training / Java..."
    organization = models.CharField(max_length=200) # "GeeksForGeeks"
    tech_stack = models.CharField(max_length=500, blank=True)  # "Java, Javascript, Certification"
    start_date = models.CharField(max_length=50, blank=True)   # "May 2024"
    end_date = models.CharField(max_length=50, blank=True)     # "Aug 2024"
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.title


class ResumeProject(models.Model):
    """
    Individual project entries. Project title and dates are IMMUTABLE.
    Only bullet order/content and project ORDER within section is AI-editable.
    """
    resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE, related_name='projects')
    title = models.CharField(max_length=300)           # "InternRecom" — IMMUTABLE
    tech_stack = models.JSONField(default=list)        # ["TF-IDF","K8s","Terraform"] — IMMUTABLE
    start_date = models.CharField(max_length=50, blank=True)  # "Oct 2025" — IMMUTABLE
    end_date = models.CharField(max_length=50, blank=True)    # "Apr 2026" — IMMUTABLE
    github_url = models.URLField(blank=True)           # hyperlink from PDF
    original_order = models.PositiveIntegerField(default=0)   # order in master CV
    embedding = models.BinaryField(null=True, blank=True)     # cached numpy vector

    class Meta:
        ordering = ['original_order']

    def __str__(self):
        return self.title


class ResumeBullet(models.Model):
    """
    Individual bullet point text.
    original_text is IMMUTABLE after parse.
    The AI may generate rewritten variants stored in GeneratedResumeBullet.
    """
    project = models.ForeignKey(
        ResumeProject, on_delete=models.CASCADE,
        related_name='bullets', null=True, blank=True
    )
    training = models.ForeignKey(
        ResumeTraining, on_delete=models.CASCADE,
        related_name='bullets', null=True, blank=True
    )
    original_text = models.TextField()    # exact text from CV — NEVER modify
    embedding = models.BinaryField(null=True, blank=True)  # cached embedding
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.original_text[:80]


class ResumeSkill(models.Model):
    """
    Skills grouped by category. Order within category is AI-editable.
    No new skills may be added by AI.
    """
    CATEGORY_CHOICES = [
        ('languages', 'Languages'),
        ('frameworks', 'Technologies/Frameworks'),
        ('domain', 'Domain Skills'),
        ('tools', 'Tools'),
        ('other', 'Other'),
    ]
    resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE, related_name='skills')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    category_label = models.CharField(max_length=100)  # exact label from CV e.g. "Domain Skills"
    skills = models.JSONField(default=list)  # ["MySQL","MongoDB","Git","Docker"]
    original_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['original_order']

    def __str__(self):
        return f"{self.category_label}: {', '.join(self.skills)}"


class ResumeEducation(models.Model):
    """
    Education entries. ALL fields IMMUTABLE after parse.
    """
    resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE, related_name='education')
    institution = models.CharField(max_length=300)   # "Lovely Professional University" — IMMUTABLE
    degree = models.CharField(max_length=300)        # "Bachelor of Technology..." — IMMUTABLE
    score = models.CharField(max_length=50, blank=True)  # "CGPA: 7.53" or "73.6%" — IMMUTABLE
    year = models.CharField(max_length=50, blank=True)   # "2022–2026" — IMMUTABLE
    location = models.CharField(max_length=200, blank=True)  # "Phagwara, Punjab" — IMMUTABLE
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.institution} ({self.year})"


class ResumeCertification(models.Model):
    """
    Certification entries. ALL fields IMMUTABLE after parse.
    """
    resume = models.ForeignKey(MasterResume, on_delete=models.CASCADE, related_name='certifications')
    name = models.CharField(max_length=300)     # "Java Programming" — IMMUTABLE
    issuer = models.CharField(max_length=200)   # "GFG" — IMMUTABLE
    date = models.CharField(max_length=50, blank=True)  # "Sep 2025" — IMMUTABLE
    credential_url = models.URLField(blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.name} — {self.issuer} ({self.date})"
