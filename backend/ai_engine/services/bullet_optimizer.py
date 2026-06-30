"""
Bullet Selector + Optimizer
============================
Selects the best bullets per project based on JD similarity,
then uses Ollama to rewrite them with improved clarity and keyword density.

STRICT RULES:
  - Never invent technologies not in the original bullet or project tech stack
  - Never invent metrics or achievements
  - Never change factual meaning
  - Output always validated by validation_engine.py before use
"""
from __future__ import annotations

import logging
from . import ollama_service

logger = logging.getLogger(__name__)


# ─── Bullet Selector ─────────────────────────────────────────────────────────

def select_best_bullets(
    project,
    bullet_scores: dict[int, float],
    max_bullets: int = 4
) -> list:
    """
    Select the top N bullet points from a project based on JD relevance scores.

    Args:
        project:       ResumeProject model instance.
        bullet_scores: Dict of {bullet_id: similarity_score}.
        max_bullets:   Maximum bullets to include (default 4).

    Returns:
        List of ResumeBullet instances, sorted by relevance.
    """
    bullets = list(project.bullets.all())
    if not bullets:
        return []

    # Score each bullet (fall back to 0 if not in scores)
    scored = [(b, bullet_scores.get(b.id, 0.0)) for b in bullets]
    scored.sort(key=lambda x: x[1], reverse=True)

    selected = [b for b, score in scored[:max_bullets]]
    # Maintain original order within selection for natural reading
    selected.sort(key=lambda b: b.order)
    return selected


def reorder_skills(master_resume, jd) -> dict:
    """
    Reorder skills within each category so the most JD-relevant skills appear first.
    Returns a dict matching ResumeSkill category structure.

    RULE: Only reorders existing skills. Never adds or removes.
    """
    from resume.models import ResumeSkill

    jd_keywords_lower = {kw.lower() for kw in jd.ats_keywords + jd.tech_keywords}
    reordered: dict = {}

    for skill_row in ResumeSkill.objects.filter(resume=master_resume).order_by('original_order'):
        # Score each skill: 1.0 if in JD, 0.0 if not
        scored_skills = []
        for skill in skill_row.skills:
            score = 1.0 if skill.lower() in jd_keywords_lower else 0.0
            scored_skills.append((skill, score))
        # Sort by score descending (stable sort preserves original order for ties)
        scored_skills.sort(key=lambda x: x[1], reverse=True)
        reordered[skill_row.category] = {
            'label': skill_row.category_label,
            'skills': [s for s, _ in scored_skills]
        }

    return reordered


# ─── Bullet Optimizer ────────────────────────────────────────────────────────

BULLET_OPTIMIZE_PROMPT = """You are a professional resume writer with expertise in ATS optimization.

TASK: Rewrite the bullet point below to better match the job description context.

STRICT RULES (you MUST follow ALL of these):
1. Use ONLY facts, technologies, and actions present in the original bullet.
2. Do NOT add any technology, tool, metric, or responsibility not in the original.
3. Do NOT invent percentage improvements or numbers not in the original.
4. Preserve the factual meaning completely.
5. Start with a strong action verb.
6. Keep the rewritten bullet to 1-2 sentences.
7. Return ONLY the rewritten bullet text, nothing else.

Original Bullet:
{original_bullet}

Job Description Keywords (for ATS context only — only use these if they are ALREADY in the original):
{jd_keywords}

Rewritten Bullet:"""


def optimize_bullet(
    original_text: str,
    jd_keywords: list[str],
    project_tech_stack: list[str],
    model: str | None = None
) -> str:
    """
    Use Ollama to rewrite a bullet for better ATS alignment.
    Falls back to the original text if Ollama is unavailable or output fails validation.

    Args:
        original_text:     The original bullet text from the CV.
        jd_keywords:       Top JD keywords for context.
        project_tech_stack: Technologies listed in the project (guardrail for validation).
        model:             Ollama model name (auto-detected if None).

    Returns:
        Optimized bullet text, or original_text if optimization fails.
    """
    from .validation_engine import validate_bullet

    if not ollama_service.is_ollama_running():
        logger.info("Ollama not available; returning original bullet.")
        return original_text

    kw_sample = ', '.join(jd_keywords[:15])
    prompt = BULLET_OPTIMIZE_PROMPT.format(
        original_bullet=original_text,
        jd_keywords=kw_sample,
    )

    optimized = ollama_service.generate(prompt, model=model, temperature=0.2)

    if not optimized:
        return original_text

    # Clean up (remove quotes, leading/trailing whitespace)
    optimized = optimized.strip().strip('"\'')

    # Validate — if fails, return original
    is_valid, reason = validate_bullet(
        original_text=original_text,
        rewritten_text=optimized,
        project_tech_stack=project_tech_stack,
    )
    if not is_valid:
        logger.warning(f"Bullet validation failed: {reason}. Using original.")
        return original_text

    return optimized


def optimize_all_bullets_for_project(
    project,
    selected_bullets: list,
    jd,
    bullet_scores: dict[int, float]
) -> dict[int, str]:
    """
    Optimize all selected bullets for a project.
    Returns {bullet_id: optimized_text}.
    """
    results: dict[int, str] = {}
    model = ollama_service.get_available_model()

    for bullet in selected_bullets:
        optimized = optimize_bullet(
            original_text=bullet.original_text,
            jd_keywords=jd.ats_keywords,
            project_tech_stack=project.tech_stack,
            model=model,
        )
        results[bullet.id] = optimized
        logger.info(
            f"Bullet {bullet.id} optimized "
            f"({'changed' if optimized != bullet.original_text else 'unchanged'})"
        )

    return results
