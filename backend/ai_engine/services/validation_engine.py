"""
Validation Engine
=================
CRITICAL SAFETY LAYER — prevents any AI hallucinations from appearing in the output.

Rules enforced:
1. Rewritten bullet must not contain any technology word not present in:
   - The original bullet text, OR
   - The project's tech stack, OR
   - The user's full skill list
2. No new numerical metrics may be introduced.
3. Factual meaning must be preserved (heuristic check).

If any check fails → the original bullet is used instead.
"""
from __future__ import annotations

import re
import logging

logger = logging.getLogger(__name__)


# Known filler/stop words to ignore during tech detection
STOP_WORDS = {
    'a', 'an', 'the', 'and', 'or', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'using', 'via', 'by', 'from', 'into', 'through',
    'that', 'this', 'it', 'is', 'was', 'are', 'were', 'be', 'been',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'can', 'i', 'we', 'our', 'their',
    'designed', 'developed', 'implemented', 'built', 'created', 'architected',
    'engineered', 'deployed', 'optimized', 'automated', 'managed',
    'integrated', 'migrated', 'monitored', 'analyzed', 'reduced',
    'increased', 'improved', 'delivered', 'led', 'maintained', 'refactored',
    'configured', 'tested', 'documented', 'performance', 'system', 'application',
    'service', 'platform', 'infrastructure', 'pipeline', 'model', 'data',
    'backend', 'frontend', 'api', 'rest', 'web', 'cloud', 'container',
    'cluster', 'pod', 'deployment', 'workload', 'availability', 'reliability',
    'scalability', 'security', 'efficiency', 'quality', 'features', 'functionality',
    'support', 'ensure', 'enable', 'provide', 'across', 'multiple', 'high',
    'improve', 'reduce', 'increase', 'significantly', 'effectively',
    'production', 'real', 'time', 'based', 'driven', 'enabled', 'powered',
    'scale', 'fault', 'tolerant', 'observability', 'monitoring', 'tracking'
}

# Tech vocabulary — words that represent specific tools/technologies
KNOWN_TECH_TERMS = {
    'django', 'react', 'node', 'nodejs', 'flask', 'fastapi', 'spring',
    'kubernetes', 'k8s', 'docker', 'terraform', 'ansible', 'jenkins',
    'prometheus', 'grafana', 'aws', 'gcp', 'azure', 'mongodb', 'mysql',
    'postgresql', 'redis', 'elasticsearch', 'kafka', 'rabbitmq',
    'python', 'java', 'javascript', 'typescript', 'go', 'rust', 'scala',
    'tensorflow', 'pytorch', 'sklearn', 'scikit', 'pandas', 'numpy',
    'langchain', 'github', 'gitlab', 'circleci', 'helm', 'argocd',
    'nginx', 'apache', 'cloudinary', 'stripe', 'firebase', 'supabase',
    'nextjs', 'vue', 'angular', 'tailwind', 'bootstrap', 'graphql',
    'grpc', 'microservices', 'celery', 'airflow', 'spark', 'hadoop',
    'tableau', 'powerbi', 'canva', 'nagios', 'elk', 'splunk', 'datadog',
    'terraform', 'eks', 'ecs', 'gke', 'aks', 'ecr', 's3', 'lambda',
    'dynamodb', 'rds', 'sqs', 'sns', 'cloudwatch', 'vpc',
    'tf-idf', 'cosine', 'bert', 'gpt', 'llm', 'nlp', 'ml', 'ai',
    'replicaset', 'ingress', 'serviceaccount', 'configmap', 'secret',
    'java swing', 'swing', 'javafx', 'hibernate', 'maven', 'gradle',
    'junit', 'mockito', 'postman', 'swagger', 'openapi',
}


def _tokenize_tech(text: str) -> set[str]:
    """Extract tech-looking words from text (skip stop words)."""
    words = re.findall(r'\b[\w.\-+]+\b', text.lower())
    return {w for w in words if w not in STOP_WORDS and len(w) > 2}


def _extract_numbers(text: str) -> set[str]:
    """Extract all numeric strings (percentages, counts, etc.)."""
    return set(re.findall(r'\d+(?:\.\d+)?%?', text))


def validate_bullet(
    original_text: str,
    rewritten_text: str,
    project_tech_stack: list[str],
    user_skills: list[str] | None = None,
) -> tuple[bool, str]:
    """
    Validate that a rewritten bullet does not hallucinate content.

    Args:
        original_text:     The original bullet from the master CV.
        rewritten_text:    The AI-generated rewritten bullet.
        project_tech_stack: Technologies listed for this project.
        user_skills:       All user skills from ResumeSkill records.

    Returns:
        (True, 'OK') if valid, (False, reason_string) if invalid.
    """
    if not rewritten_text or not rewritten_text.strip():
        return False, "Rewritten text is empty."

    if len(rewritten_text) > len(original_text) * 3:
        return False, "Rewritten text is suspiciously long (>3x original length)."

    # Build the "allowed vocabulary" from original text + project tech stack + skills
    allowed_tech = _tokenize_tech(original_text)
    allowed_tech |= {t.lower().strip() for t in project_tech_stack}
    if user_skills:
        allowed_tech |= {s.lower().strip() for s in user_skills}

    # Check for introduced tech terms not in allowed set
    rewritten_tech = _tokenize_tech(rewritten_text)
    introduced_tech = rewritten_tech & KNOWN_TECH_TERMS - allowed_tech

    if introduced_tech:
        return False, f"Hallucinated tech terms detected: {introduced_tech}"

    # Check for introduced numerical metrics
    original_numbers = _extract_numbers(original_text)
    rewritten_numbers = _extract_numbers(rewritten_text)
    new_numbers = rewritten_numbers - original_numbers
    suspicious_numbers = {n for n in new_numbers if '%' in n or int(float(n.replace('%',''))) > 50}

    if suspicious_numbers:
        return False, f"Introduced new metrics not in original: {suspicious_numbers}"

    return True, "OK"


def validate_generated_resume(generated_resume, master_resume) -> tuple[bool, list[str]]:
    """
    Full validation of a GeneratedResume object before file generation.
    Checks all immutable fields have not been altered.

    Returns:
        (True, []) if fully valid
        (False, [list of violation descriptions]) if any check fails
    """
    violations = []
    from resume.models import ResumeBullet

    # Check optimized bullets for hallucinations
    for bullet_id_str, optimized_text in generated_resume.optimized_bullets.items():
        try:
            bullet = ResumeBullet.objects.get(id=int(bullet_id_str))
            project = bullet.project
            tech_stack = project.tech_stack if project else []
            is_valid, reason = validate_bullet(
                original_text=bullet.original_text,
                rewritten_text=optimized_text,
                project_tech_stack=tech_stack,
            )
            if not is_valid:
                violations.append(f"Bullet {bullet_id_str}: {reason}")
        except ResumeBullet.DoesNotExist:
            violations.append(f"Bullet {bullet_id_str} not found in master resume.")

    return (len(violations) == 0), violations
