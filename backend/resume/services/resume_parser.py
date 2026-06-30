"""
Resume Parser Service
=====================
Extracts structured data from uploaded PDF/DOCX resumes.

Specifically calibrated for Nihal Kumar Singh's CV format:
  Section order: Training → Projects → Certifications → Skills → Education

Supports:
  - PDF  via PyMuPDF (fitz)
  - DOCX via python-docx + mammoth

Returns a ParsedResume dataclass ready to be stored in the database.
"""
from __future__ import annotations

import re
import io
import logging
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


# ─── Parsed Data Structures ──────────────────────────────────────────────────

@dataclass
class ParsedPersonalInfo:
    full_name: str = ''
    location: str = ''
    phone: str = ''
    email: str = ''
    linkedin_url: str = ''
    github_url: str = ''
    portfolio_url: str = ''


@dataclass
class ParsedBullet:
    text: str
    order: int


@dataclass
class ParsedTraining:
    title: str
    organization: str
    tech_stack: str
    start_date: str
    end_date: str
    bullets: list[ParsedBullet] = field(default_factory=list)
    order: int = 0


@dataclass
class ParsedProject:
    title: str
    tech_stack: list[str]
    start_date: str
    end_date: str
    github_url: str
    bullets: list[ParsedBullet] = field(default_factory=list)
    original_order: int = 0


@dataclass
class ParsedSkillCategory:
    category_label: str
    category_key: str
    skills: list[str]
    original_order: int = 0


@dataclass
class ParsedEducation:
    institution: str
    degree: str
    score: str
    year: str
    location: str
    order: int = 0


@dataclass
class ParsedCertification:
    name: str
    issuer: str
    date: str
    credential_url: str = ''
    order: int = 0


@dataclass
class ParsedResume:
    personal_info: ParsedPersonalInfo = field(default_factory=ParsedPersonalInfo)
    trainings: list[ParsedTraining] = field(default_factory=list)
    projects: list[ParsedProject] = field(default_factory=list)
    certifications: list[ParsedCertification] = field(default_factory=list)
    skills: list[ParsedSkillCategory] = field(default_factory=list)
    education: list[ParsedEducation] = field(default_factory=list)


# ─── Text Extraction ─────────────────────────────────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract all text from PDF using PyMuPDF."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=file_bytes, filetype='pdf')
        pages = [page.get_text('text') for page in doc]
        doc.close()
        return '\n'.join(pages)
    except Exception as exc:
        logger.error(f"PDF extraction failed: {exc}")
        raise


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract all text from DOCX using python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_bytes))
        paragraphs = [p.text for p in doc.paragraphs]
        return '\n'.join(paragraphs)
    except Exception as exc:
        logger.error(f"DOCX extraction failed: {exc}")
        raise


# ─── Section Detectors ───────────────────────────────────────────────────────

SECTION_HEADERS = {
    'training':         r'^Training\s*$',
    'projects':         r'^Projects\s*$',
    'certifications':   r'^Certificates\s*/\s*Certifications\s*$|^Certifications?\s*$',
    'skills':           r'^Skills\s*$',
    'education':        r'^Education\s*$',
    'experience':       r'^Experience\s*$|^Work Experience\s*$',
    'summary':          r'^(Professional )?Summary\s*$|^Objective\s*$',
}


def detect_sections(lines: list[str]) -> dict[str, tuple[int, int]]:
    """
    Returns a mapping: section_name → (start_line_index, end_line_index)
    """
    markers: list[tuple[str, int]] = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        for section, pattern in SECTION_HEADERS.items():
            if re.match(pattern, stripped, re.IGNORECASE):
                markers.append((section, i))
                break

    sections: dict[str, tuple[int, int]] = {}
    for idx, (name, start) in enumerate(markers):
        end = markers[idx + 1][1] if idx + 1 < len(markers) else len(lines)
        sections[name] = (start + 1, end)  # +1 to skip the header line itself
    return sections


# ─── Field Parsers ───────────────────────────────────────────────────────────

def parse_personal_info(lines: list[str]) -> ParsedPersonalInfo:
    """
    Parse the header block (first ~5 lines) for personal info.
    Expected format from Nihal's CV:
      Line 0: "Nihal kumar singh"
      Line 1: "Hisua,  Bihar 805103"
      Line 2: "+91 7479808459   email@...   linkedin...   github..."
    """
    info = ParsedPersonalInfo()
    header_text = ' '.join(lines[:10])

    # Name: first non-empty line
    for line in lines[:5]:
        if line.strip() and not re.search(r'@|http|linkedin|github|\+\d', line, re.IGNORECASE):
            info.full_name = line.strip()
            break

    # Location: looks like "City, State Pincode"
    location_match = re.search(
        r'([A-Za-z\s]+,\s*[A-Za-z\s]+\d{6})', header_text
    )
    if location_match:
        info.location = location_match.group(1).strip()

    # Phone
    phone_match = re.search(r'(\+?\d[\d\s\-]{8,14}\d)', header_text)
    if phone_match:
        info.phone = phone_match.group(1).strip()

    # Email
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}', header_text)
    if email_match:
        info.email = email_match.group(0)

    # LinkedIn
    linkedin_match = re.search(r'linkedin\.com/in/[\w\-]+/?', header_text, re.IGNORECASE)
    if linkedin_match:
        info.linkedin_url = 'https://' + linkedin_match.group(0).rstrip('/')

    # GitHub
    github_match = re.search(r'github\.com/[\w\-]+', header_text, re.IGNORECASE)
    if github_match:
        info.github_url = 'https://' + github_match.group(0)

    return info


def parse_date_range(text: str) -> tuple[str, str]:
    """
    Extract start and end dates from strings like "Oct 2025 - Apr 2026" or
    "May 2024 – Aug 2024".
    Returns ('Oct 2025', 'Apr 2026').
    """
    pattern = r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})\s*[-–]\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}|Present|present)'
    match = re.search(pattern, text)
    if match:
        return match.group(1).strip(), match.group(2).strip()
    # Year range like "2022 – 2026"
    year_match = re.search(r'(\d{4})\s*[-–]\s*(\d{4}|Present)', text)
    if year_match:
        return year_match.group(1), year_match.group(2)
    return '', ''


def parse_tech_stack(text: str) -> list[str]:
    """
    Extract the tech stack from the project subtitle line.
    E.g. "InternRecom / TF-IDF, Cosine Similarity, Kubernetes, ..."
    Returns list of individual technologies.
    """
    # After the slash
    slash_idx = text.find('/')
    if slash_idx != -1:
        tech_str = text[slash_idx + 1:]
        # Remove date patterns
        tech_str = re.sub(
            r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}\s*[-–]\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}',
            '', tech_str
        )
        techs = [t.strip() for t in tech_str.split(',') if t.strip()]
        return techs
    return []


def is_bullet(line: str) -> bool:
    stripped = line.strip()
    return stripped.startswith(('•', '-', '–', '*', '▸', '◦'))


def clean_bullet(line: str) -> str:
    return re.sub(r'^[\s•\-–\*▸◦]+', '', line).strip()


# ─── Section Parsers ─────────────────────────────────────────────────────────

def parse_training_section(lines: list[str]) -> list[ParsedTraining]:
    trainings: list[ParsedTraining] = []
    current: Optional[ParsedTraining] = None
    bullet_order = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Detect training header: "DSA – ..." or "DSA -"
        if re.match(r'^[A-Z][A-Za-z\s]+[-–]', stripped) and not is_bullet(stripped):
            if current:
                trainings.append(current)
            # Parse title and dates
            start, end = parse_date_range(stripped)
            # Organization is usually next non-bullet line (italic in PDF → separate line)
            current = ParsedTraining(
                title=stripped,
                organization='',
                tech_stack='',
                start_date=start,
                end_date=end,
                order=len(trainings),
            )
            bullet_order = 0

        elif current and not is_bullet(stripped) and not current.organization:
            # First non-bullet line after header is the organization
            if not re.search(r'\d{4}', stripped):
                current.organization = stripped

        elif current and is_bullet(stripped):
            current.bullets.append(ParsedBullet(
                text=clean_bullet(stripped),
                order=bullet_order
            ))
            bullet_order += 1

    if current:
        trainings.append(current)

    return trainings


def parse_projects_section(lines: list[str]) -> list[ParsedProject]:
    projects: list[ParsedProject] = []
    current: Optional[ParsedProject] = None
    bullet_order = 0
    project_order = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # New project: line that has a date range and is not a bullet
        has_date = bool(re.search(
            r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}', stripped
        ))
        if has_date and not is_bullet(stripped):
            if current:
                projects.append(current)
                project_order += 1
            start, end = parse_date_range(stripped)
            # Title: text before '/' or before date
            title_match = re.match(r'^([^/\n]+?)(?:\s*/\s*|\s+(?:Jan|Feb|Mar))', stripped)
            title = title_match.group(1).strip() if title_match else stripped
            tech = parse_tech_stack(stripped)
            current = ParsedProject(
                title=title,
                tech_stack=tech,
                start_date=start,
                end_date=end,
                github_url='',
                original_order=project_order,
            )
            bullet_order = 0

        elif current and is_bullet(stripped):
            current.bullets.append(ParsedBullet(
                text=clean_bullet(stripped),
                order=bullet_order
            ))
            bullet_order += 1

    if current:
        projects.append(current)

    return projects


def parse_certifications_section(lines: list[str]) -> list[ParsedCertification]:
    certs: list[ParsedCertification] = []
    order = 0

    for line in lines:
        stripped = line.strip()
        if not stripped or is_bullet(stripped):
            continue

        # Pattern: "Java Programming - GFG    Sep 2025"
        date_match = re.search(r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}|SEP\s+\d{4}|OCT\s+\d{4})', stripped, re.IGNORECASE)
        date = date_match.group(1).strip() if date_match else ''

        # Remove date from line
        cert_part = stripped[:date_match.start()].strip() if date_match else stripped

        # Split on " - " to get name and issuer
        if ' - ' in cert_part:
            parts = cert_part.split(' - ', 1)
            name = parts[0].strip()
            issuer = parts[1].strip()
        else:
            name = cert_part
            issuer = ''

        if name:
            certs.append(ParsedCertification(
                name=name, issuer=issuer, date=date, order=order
            ))
            order += 1

    return certs


SKILL_CATEGORY_MAP = {
    'languages':    'languages',
    'technologies': 'frameworks',
    'frameworks':   'frameworks',
    'domain':       'domain',
    'tools':        'tools',
}


def parse_skills_section(lines: list[str]) -> list[ParsedSkillCategory]:
    skill_categories: list[ParsedSkillCategory] = []
    order = 0

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Pattern: "Languages: Java" or "Tools: MySQL, MongoDB, ..."
        colon_idx = stripped.find(':')
        if colon_idx != -1:
            label = stripped[:colon_idx].strip()
            skills_str = stripped[colon_idx + 1:].strip()
            skills_list = [s.strip() for s in skills_str.split(',') if s.strip()]
            # Determine category key
            label_lower = label.lower()
            category_key = 'other'
            for key, mapped in SKILL_CATEGORY_MAP.items():
                if key in label_lower:
                    category_key = mapped
                    break
            skill_categories.append(ParsedSkillCategory(
                category_label=label,
                category_key=category_key,
                skills=skills_list,
                original_order=order,
            ))
            order += 1

    return skill_categories


def parse_education_section(lines: list[str]) -> list[ParsedEducation]:
    education: list[ParsedEducation] = []
    order = 0
    i = 0

    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue

        # University/school names: bold-looking lines without bullets
        # Detect by presence of a following line with degree info or score
        has_year = bool(re.search(r'\d{4}\s*[-–]\s*\d{4}|\d{4}', line))

        if not is_bullet(line) and (
            any(kw in line for kw in ['University', 'School', 'College', 'Institute'])
            or (has_year and not re.search(r'%|CGPA|Percentage', line, re.IGNORECASE))
        ):
            year_match = re.search(r'(\d{4}\s*[-–]\s*\d{4})', line)
            year = year_match.group(1) if year_match else ''
            # Institution name is everything before the year
            institution = line[:year_match.start()].strip() if year_match else line

            # Location might be on the same line after year
            location_match = re.search(r'\d{4}\s*[-–]\s*\d{4}\s+([\w\s,]+)$', line)
            location = location_match.group(1).strip() if location_match else ''

            # Look ahead for degree line and score line
            degree = ''
            score = ''
            j = i + 1
            while j < len(lines) and j < i + 5:
                next_line = lines[j].strip()
                if not next_line:
                    j += 1
                    continue
                score_match = re.search(r'CGPA[:\s]*([\d.]+)|(\d+(?:\.\d+)?)\s*%|Percentage[:\s]*([\d.]+)', next_line, re.IGNORECASE)
                if score_match:
                    score = next_line
                    j += 1
                    continue
                if re.search(r'Bachelor|Master|12th|10th|B\.Tech|B\.E\.|M\.Tech', next_line, re.IGNORECASE):
                    degree = next_line
                    j += 1
                    continue
                break

            if institution:
                education.append(ParsedEducation(
                    institution=institution,
                    degree=degree,
                    score=score,
                    year=year,
                    location=location,
                    order=order,
                ))
                order += 1
                i = j
                continue
        i += 1

    return education


# ─── Main Parser ─────────────────────────────────────────────────────────────

def parse_resume(file_bytes: bytes, file_type: str) -> ParsedResume:
    """
    Main entry point.

    Args:
        file_bytes: Raw bytes of the uploaded resume file.
        file_type:  'pdf' or 'docx'

    Returns:
        ParsedResume dataclass with all extracted sections.
    """
    if file_type == 'pdf':
        raw_text = extract_text_from_pdf(file_bytes)
    elif file_type in ('docx', 'doc'):
        raw_text = extract_text_from_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file type: {file_type}")

    lines = raw_text.splitlines()
    sections = detect_sections(lines)

    logger.info(f"Detected sections: {list(sections.keys())}")

    result = ParsedResume()

    # Personal info is always the first block before any section
    first_section_start = min((v[0] for v in sections.values()), default=len(lines))
    result.personal_info = parse_personal_info(lines[:first_section_start])

    if 'training' in sections:
        s, e = sections['training']
        result.trainings = parse_training_section(lines[s:e])

    if 'projects' in sections:
        s, e = sections['projects']
        result.projects = parse_projects_section(lines[s:e])

    if 'certifications' in sections:
        s, e = sections['certifications']
        result.certifications = parse_certifications_section(lines[s:e])

    if 'skills' in sections:
        s, e = sections['skills']
        result.skills = parse_skills_section(lines[s:e])

    if 'education' in sections:
        s, e = sections['education']
        result.education = parse_education_section(lines[s:e])

    logger.info(
        f"Parsed: {len(result.trainings)} training(s), "
        f"{len(result.projects)} project(s), "
        f"{len(result.certifications)} cert(s), "
        f"{len(result.skills)} skill category(ies), "
        f"{len(result.education)} education entry(ies)"
    )
    return result
