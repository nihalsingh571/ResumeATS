import json
from django.test import TestCase
from django.contrib.auth import get_user_model
from resume.models import MasterResume, ResumeProject, ResumeBullet, ResumeSkill
from resume.services.resume_parser import parse_date_range, parse_tech_stack, parse_personal_info
from job_description.services.jd_parser import parse_jd
from ai_engine.services.validation_engine import validate_bullet
from ai_engine.services.ats_engine import calculate_ats_score
from ai_engine.services.similarity_engine import _tech_overlap_score
from unittest.mock import patch
import numpy as np

User = get_user_model()

class ResumeParserTestCase(TestCase):
    def test_parse_date_range(self):
        start, end = parse_date_range("Oct 2025 - Apr 2026")
        self.assertEqual(start, "Oct 2025")
        self.assertEqual(end, "Apr 2026")

        start2, end2 = parse_date_range("May 2024 – Aug 2024")
        self.assertEqual(start2, "May 2024")
        self.assertEqual(end2, "Aug 2024")

    def test_parse_tech_stack(self):
        techs = parse_tech_stack("InternRecom / TF-IDF, Cosine Similarity, Kubernetes, Terraform")
        self.assertIn("TF-IDF", techs)
        self.assertIn("Kubernetes", techs)
        self.assertIn("Terraform", techs)

    def test_parse_personal_info(self):
        lines = [
            "Nihal kumar singh",
            "Hisua, Bihar 805103",
            "+91 7479808459  nihalsinghwithroman@gmail.com  linkedin.com/in/nihal-kumar-singhdeveloper/  github.com/nihalsingh571"
        ]
        info = parse_personal_info(lines)
        self.assertEqual(info.full_name, "Nihal kumar singh")
        self.assertEqual(info.phone, "+91 7479808459")
        self.assertEqual(info.email, "nihalsinghwithroman@gmail.com")
        self.assertIn("nihalsingh571", info.github_url)


class JDParserTestCase(TestCase):
    def test_parse_jd(self):
        jd_text = """
        We are looking for a Senior Python Developer with experience in Django, React, and AWS.
        You will write clean SQL queries, containerize with Docker, and manage Postgres databases.
        Required qualifications: Python, SQL, Docker.
        """
        # Patch KeyBERT keyword extraction to avoid loading transformer in simple test
        with patch('job_description.services.jd_parser._extract_keywords_keybert', return_value=['python', 'django', 'react']):
            parsed = parse_jd(jd_text)
            self.assertIn("python", parsed.programming_languages)
            self.assertIn("django", parsed.frameworks)
            self.assertIn("aws", parsed.cloud_platforms)
            self.assertIn("docker", parsed.devops_tools)
            self.assertIn("postgres", parsed.databases)


class AIValidationTestCase(TestCase):
    def test_validate_bullet_success(self):
        original = "Implemented user authentication and cart management using React and Node.js."
        # Rewritten is valid because it uses React, Node.js and SQL (SQL is in project_tech_stack)
        rewritten = "Architected secure user authentication and database queries using React, Node.js and SQL."
        tech_stack = ["React", "Node.js", "SQL"]
        
        is_valid, reason = validate_bullet(original, rewritten, tech_stack)
        self.assertTrue(is_valid, f"Validation failed: {reason}")

    def test_validate_bullet_hallucination_tech(self):
        original = "Implemented user authentication and cart management using React and Node.js."
        # Rewritten is invalid because Kubernetes is not in the original or tech_stack
        rewritten = "Deployed user authentication using Kubernetes and React."
        tech_stack = ["React", "Node.js"]
        
        is_valid, reason = validate_bullet(original, rewritten, tech_stack)
        self.assertFalse(is_valid)
        self.assertIn("kubernetes", reason.lower())

    def test_validate_bullet_hallucination_metric(self):
        original = "Implemented user authentication and cart management using React and Node.js."
        # Rewritten introduces a metric "90%" not in the original
        rewritten = "Improved page load times by 90% by optimizing user authentication using React."
        tech_stack = ["React", "Node.js"]
        
        is_valid, reason = validate_bullet(original, rewritten, tech_stack)
        self.assertFalse(is_valid)
        self.assertIn("90%", reason)


class ATSEngineTestCase(TestCase):
    def test_tech_overlap_score(self):
        proj_techs = ["Docker", "Kubernetes", "AWS", "Python"]
        jd_techs = ["Python", "AWS", "Terraform"]
        score = _tech_overlap_score(proj_techs, jd_techs)
        # Jaccard overlap: Python, AWS are in common (2). Union: Docker, Kubernetes, AWS, Python, Terraform (5).
        # Score should be 2/5 = 0.4
        self.assertAlmostEqual(score, 0.4)
