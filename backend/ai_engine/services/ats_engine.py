"""
ATS Engine
==========
Calculates weighted ATS score (0–100) and detailed breakdown.
Also generates improvement suggestions.
"""
from __future__ import annotations

import re
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ATSScore:
    overall: float                        # 0–100 final weighted score
    keyword_match: float                  # 0–100
    semantic_match: float                 # 0–100
    skill_relevance: float                # 0–100
    project_relevance: float              # 0–100
    readability: float                    # 0–100
    matched_keywords: list[str]
    missing_keywords: list[str]
    keyword_density: float
    project_ranking: list[dict]
    suggestions: list[dict]
    weak_sections: list[str]


def _keyword_match_score(
    resume_text: str,
    jd_keywords: list[str]
) -> tuple[float, list[str], list[str], float]:
    """
    Calculate keyword coverage.
    Returns: (score 0–100, matched_keywords, missing_keywords, density)
    """
    if not jd_keywords:
        return 0.0, [], [], 0.0

    text_lower = resume_text.lower()
    words = re.findall(r'\b\w+\b', text_lower)
    total_words = len(words) or 1

    matched = []
    missing = []
    for kw in jd_keywords:
        pattern = r'\b' + re.escape(kw.lower()) + r'\b'
        if re.search(pattern, text_lower):
            matched.append(kw)
        else:
            missing.append(kw)

    score = (len(matched) / len(jd_keywords)) * 100 if jd_keywords else 0
    # Count how many times JD keywords appear (keyword density)
    kw_occurrences = sum(
        len(re.findall(r'\b' + re.escape(kw.lower()) + r'\b', text_lower))
        for kw in matched
    )
    density = (kw_occurrences / total_words) * 100

    return round(score, 2), matched, missing, round(density, 4)


def _skill_relevance_score(skill_scores: dict[str, float]) -> float:
    """Average skill relevance score, scaled to 0–100."""
    if not skill_scores:
        return 0.0
    avg = sum(skill_scores.values()) / len(skill_scores)
    return round(avg * 100, 2)


def _project_relevance_score(project_scores) -> float:
    """Average composite score of top-N projects, scaled to 0–100."""
    if not project_scores:
        return 0.0
    top_scores = [ps.composite_score for ps in project_scores[:3]]
    avg = sum(top_scores) / len(top_scores)
    return round(avg * 100, 2)


def _readability_score(bullets: list[str]) -> float:
    """
    Heuristic readability check:
    - Action verbs at start of bullet (weight: 40%)
    - Bullet length (40-120 chars ideal) (weight: 30%)
    - No excessive jargon / wall of text (weight: 30%)
    """
    strong_verbs = {
        'designed', 'developed', 'implemented', 'built', 'architected',
        'engineered', 'deployed', 'optimized', 'automated', 'managed',
        'integrated', 'migrated', 'monitored', 'analyzed', 'reduced',
        'increased', 'improved', 'delivered', 'led', 'created'
    }
    if not bullets:
        return 0.0

    action_verb_score = 0.0
    length_score = 0.0

    for bullet in bullets:
        first_word = bullet.split()[0].lower().rstrip('.,') if bullet.split() else ''
        if first_word in strong_verbs:
            action_verb_score += 1
        length = len(bullet)
        if 40 <= length <= 150:
            length_score += 1
        elif length < 40:
            length_score += 0.3
        else:
            length_score += 0.6

    n = len(bullets)
    combined = ((action_verb_score / n) * 0.4 + (length_score / n) * 0.6) * 100
    return round(combined, 2)


def _generate_suggestions(
    matched: list[str],
    missing: list[str],
    project_scores,
    skill_scores: dict[str, float]
) -> tuple[list[dict], list[str]]:
    """Generate actionable suggestions and list weak sections."""
    suggestions = []
    weak_sections = []

    if missing:
        top_missing = missing[:5]
        suggestions.append({
            'type': 'keyword_gap',
            'priority': 'high',
            'message': f"Your resume is missing these important JD keywords: {', '.join(top_missing)}",
            'action': 'Consider highlighting these technologies in your project bullets if they are genuinely part of your experience.'
        })
        weak_sections.append('Keyword Coverage')

    low_skill = [k for k, v in skill_scores.items() if v < 0.3]
    if low_skill:
        suggestions.append({
            'type': 'skill_gap',
            'priority': 'medium',
            'message': f"Skills with low JD alignment: {', '.join(low_skill[:3])}",
            'action': 'Reorder skill categories to show your most relevant tools first.'
        })
        weak_sections.append('Skills Section')

    if project_scores and project_scores[-1].composite_score < 0.3:
        suggestions.append({
            'type': 'project_relevance',
            'priority': 'low',
            'message': f"Project '{project_scores[-1].title}' has low relevance to this JD (score: {project_scores[-1].composite_score:.0%}).",
            'action': 'Consider placing this project last or de-emphasizing it.'
        })

    return suggestions, weak_sections


def calculate_ats_score(
    master_resume,
    jd,
    similarity_result,
    weights: dict | None = None
) -> ATSScore:
    """
    Main ATS scoring function.

    Default weights (must sum to 100):
      keyword_match:    30%
      semantic_match:   30%
      skill_relevance:  20%
      project_relevance: 20%
    """
    from resume.models import ResumeBullet, ResumeProject

    if weights is None:
        weights = {
            'keyword_match': 30,
            'semantic_match': 30,
            'skill_relevance': 20,
            'project_relevance': 20,
        }

    # Build resume text for keyword matching
    all_bullets = list(ResumeBullet.objects.filter(
        project__resume=master_resume
    ).values_list('original_text', flat=True))
    resume_text = ' '.join(all_bullets)

    # Sub-scores
    kw_score, matched, missing, density = _keyword_match_score(
        resume_text, jd.ats_keywords
    )
    semantic_score = round(similarity_result.jd_resume_similarity * 100, 2)
    skill_score = _skill_relevance_score(similarity_result.skill_scores)
    proj_score = _project_relevance_score(similarity_result.project_scores)
    readability = _readability_score(all_bullets)

    # Weighted overall
    overall = (
        kw_score     * (weights['keyword_match'] / 100) +
        semantic_score * (weights['semantic_match'] / 100) +
        skill_score  * (weights['skill_relevance'] / 100) +
        proj_score   * (weights['project_relevance'] / 100)
    )

    project_ranking = [
        {
            'title': ps.title,
            'score': ps.composite_score,
            'semantic_score': ps.semantic_score,
            'tech_overlap': ps.tech_overlap_score,
            'rank': ps.rank
        }
        for ps in similarity_result.project_scores
    ]

    suggestions, weak_sections = _generate_suggestions(
        matched, missing,
        similarity_result.project_scores,
        similarity_result.skill_scores
    )

    return ATSScore(
        overall=round(overall, 2),
        keyword_match=kw_score,
        semantic_match=semantic_score,
        skill_relevance=skill_score,
        project_relevance=proj_score,
        readability=readability,
        matched_keywords=matched,
        missing_keywords=missing,
        keyword_density=density,
        project_ranking=project_ranking,
        suggestions=suggestions,
        weak_sections=weak_sections,
    )
