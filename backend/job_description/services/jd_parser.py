"""
Job Description Parser
======================
Extracts structured fields from raw JD text using:
  - Regex patterns for common JD structures
  - KeyBERT for keyword extraction
  - spaCy for NER and action verb detection
  - Ollama (optional) for structured JSON extraction when available
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# ─── Common Tech Keywords ─────────────────────────────────────────────────────

PROGRAMMING_LANGUAGES = {
    'java', 'python', 'javascript', 'typescript', 'go', 'golang', 'rust',
    'c++', 'c#', 'kotlin', 'swift', 'ruby', 'php', 'scala', 'r', 'bash',
    'shell', 'sql', 'html', 'css', 'dart', 'perl'
}

FRAMEWORKS = {
    'react', 'angular', 'vue', 'next.js', 'nextjs', 'django', 'flask',
    'fastapi', 'spring', 'spring boot', 'express', 'node.js', 'nodejs',
    'tensorflow', 'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy',
    'langchain', 'hibernate', 'tailwindcss', 'bootstrap'
}

CLOUD_PLATFORMS = {
    'aws', 'azure', 'gcp', 'google cloud', 'digitalocean',
    'heroku', 'vercel', 'netlify', 'cloudflare', 'ibm cloud'
}

DATABASES = {
    'mysql', 'postgresql', 'postgres', 'mongodb', 'redis', 'sqlite',
    'dynamodb', 'cassandra', 'elasticsearch', 'neo4j', 'firebase',
    'supabase', 'oracle', 'mssql', 'clickhouse', 'influxdb'
}

DEVOPS_TOOLS = {
    'docker', 'kubernetes', 'k8s', 'jenkins', 'github actions', 'gitlab ci',
    'terraform', 'ansible', 'prometheus', 'grafana', 'nginx', 'apache',
    'helm', 'argocd', 'circleci', 'travis', 'vagrant', 'puppet', 'chef',
    'nagios', 'elk', 'splunk', 'datadog', 'eks', 'ecs', 'gke', 'aks'
}

EXPERIENCE_PATTERNS = [
    r'(\d+)\+?\s*years?\s*(?:of\s*)?(?:experience|exp)',
    r'(\d+)\s*-\s*(\d+)\s*years?',
    r'fresher|fresh\s*graduate|entry[\s-]level|0[\s-]1\s*years?',
    r'junior|senior|lead|principal|staff',
]

SOFT_SKILLS = {
    'communication', 'teamwork', 'leadership', 'problem solving',
    'analytical', 'critical thinking', 'collaboration', 'adaptability',
    'time management', 'attention to detail', 'self-motivated', 'agile',
    'scrum', 'kanban'
}

ACTION_VERBS = {
    'designed', 'developed', 'implemented', 'built', 'created', 'architected',
    'engineered', 'deployed', 'optimized', 'automated', 'managed', 'led',
    'collaborated', 'integrated', 'maintained', 'migrated', 'monitored',
    'configured', 'analyzed', 'tested', 'documented', 'refactored'
}


@dataclass
class ParsedJD:
    role_title: str = ''
    company_name: str = ''
    experience_level: str = ''
    programming_languages: list[str] = field(default_factory=list)
    frameworks: list[str] = field(default_factory=list)
    cloud_platforms: list[str] = field(default_factory=list)
    databases: list[str] = field(default_factory=list)
    devops_tools: list[str] = field(default_factory=list)
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    soft_skills: list[str] = field(default_factory=list)
    ats_keywords: list[str] = field(default_factory=list)
    action_verbs: list[str] = field(default_factory=list)
    responsibilities: list[str] = field(default_factory=list)
    tech_keywords: list[str] = field(default_factory=list)


def _find_in_text(text_lower: str, word_set: set[str]) -> list[str]:
    """Find all known keywords from a set that appear in the text."""
    found = []
    for word in word_set:
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(word) + r'\b'
        if re.search(pattern, text_lower, re.IGNORECASE):
            found.append(word)
    return sorted(set(found))


def _extract_role_title(text: str) -> str:
    """
    Try to extract the job title from common JD patterns:
    "Job Title: X", "Position: X", "Role: X" or the first heading-like line.
    """
    patterns = [
        r'(?:job\s*title|position|role|title)\s*[:\-]\s*(.+)',
        r'(?:we are looking for|hiring|seeking)\s+(?:a\s+|an\s+)?(.+?)(?:\s+to|\s+who|\s+with|\.|$)',
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1).strip()[:100]

    # Fallback: first line that looks like a title (short, no punctuation)
    for line in text.splitlines():
        line = line.strip()
        if 3 <= len(line.split()) <= 8 and not re.search(r'[.,:;]', line):
            return line
    return ''


def _extract_experience_level(text: str) -> str:
    for pattern in EXPERIENCE_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return m.group(0).strip()
    return ''


def _extract_keywords_keybert(text: str, top_n: int = 20) -> list[str]:
    """Use KeyBERT to extract top ATS keywords."""
    try:
        from keybert import KeyBERT
        kw_model = KeyBERT()
        keywords = kw_model.extract_keywords(
            text, keyphrase_ngram_range=(1, 2), stop_words='english', top_n=top_n
        )
        return [kw for kw, score in keywords]
    except Exception as exc:
        logger.warning(f"KeyBERT unavailable, falling back to regex: {exc}")
        return []


def _extract_responsibilities(text: str) -> list[str]:
    """Extract bullet-point responsibilities from JD text."""
    bullets = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(('•', '-', '*', '–', '▸')) and len(stripped) > 10:
            clean = re.sub(r'^[\s•\-\*–▸]+', '', stripped).strip()
            if clean:
                bullets.append(clean)
    return bullets[:20]  # limit to 20 responsibilities


def parse_jd(raw_text: str) -> ParsedJD:
    """
    Main JD parsing entry point.

    Args:
        raw_text: The raw job description text pasted by the user.

    Returns:
        ParsedJD dataclass with all extracted fields.
    """
    text_lower = raw_text.lower()
    result = ParsedJD()

    result.role_title = _extract_role_title(raw_text)
    result.experience_level = _extract_experience_level(raw_text)

    result.programming_languages = _find_in_text(text_lower, PROGRAMMING_LANGUAGES)
    result.frameworks = _find_in_text(text_lower, FRAMEWORKS)
    result.cloud_platforms = _find_in_text(text_lower, CLOUD_PLATFORMS)
    result.databases = _find_in_text(text_lower, DATABASES)
    result.devops_tools = _find_in_text(text_lower, DEVOPS_TOOLS)
    result.soft_skills = _find_in_text(text_lower, SOFT_SKILLS)
    result.action_verbs = _find_in_text(text_lower, ACTION_VERBS)
    result.responsibilities = _extract_responsibilities(raw_text)

    # Aggregate all tech keywords
    result.tech_keywords = sorted(set(
        result.programming_languages + result.frameworks +
        result.cloud_platforms + result.databases + result.devops_tools
    ))

    # Required vs preferred skills (common JD pattern)
    required_section = re.search(
        r'required\s+(?:skills?|qualifications?|experience)\s*[:\-](.+?)(?=preferred|nice to have|bonus|\Z)',
        raw_text, re.IGNORECASE | re.DOTALL
    )
    preferred_section = re.search(
        r'(?:preferred|nice to have|bonus)\s*[:\-](.+?)(?=required|\Z)',
        raw_text, re.IGNORECASE | re.DOTALL
    )
    if required_section:
        result.required_skills = _find_in_text(
            required_section.group(1).lower(),
            PROGRAMMING_LANGUAGES | FRAMEWORKS | CLOUD_PLATFORMS | DATABASES | DEVOPS_TOOLS
        )
    if preferred_section:
        result.preferred_skills = _find_in_text(
            preferred_section.group(1).lower(),
            PROGRAMMING_LANGUAGES | FRAMEWORKS | CLOUD_PLATFORMS | DATABASES | DEVOPS_TOOLS
        )

    # If no required/preferred split found, use all tech as required
    if not result.required_skills:
        result.required_skills = result.tech_keywords

    # ATS keywords: tech + keybert keywords
    keybert_keywords = _extract_keywords_keybert(raw_text)
    result.ats_keywords = sorted(set(result.tech_keywords + keybert_keywords))

    logger.info(
        f"JD Parsed: role='{result.role_title}', "
        f"tech_keywords={len(result.tech_keywords)}, "
        f"ats_keywords={len(result.ats_keywords)}"
    )
    return result
