"""
Similarity Engine
=================
Computes semantic similarity between JD and resume sections.
Used to rank projects, score skills, and drive ATS analysis.

All vectors are pre-normalized (cosine similarity = dot product).
"""
from __future__ import annotations

import logging
import numpy as np
from dataclasses import dataclass, field

from . import embedding_service as emb

logger = logging.getLogger(__name__)


@dataclass
class ProjectScore:
    project_id: int
    title: str
    semantic_score: float     # 0–1 from embedding similarity
    tech_overlap_score: float # 0–1 from technology matching
    composite_score: float    # weighted combination
    rank: int = 0


@dataclass
class SimilarityResult:
    jd_resume_similarity: float           # overall resume vs JD
    project_scores: list[ProjectScore]    # ranked project scores
    skill_scores: dict[str, float]        # skill_name → relevance score
    bullet_scores: dict[int, float]       # bullet_id → relevance score


def _get_or_compute_embedding(obj, text: str) -> np.ndarray:
    """
    Returns cached embedding if available, otherwise computes and caches it.
    obj must be a Django model instance with an `embedding` BinaryField.
    """
    if obj.embedding:
        return emb.bytes_to_vector(bytes(obj.embedding))
    vector = emb.encode(text)
    obj.embedding = emb.vector_to_bytes(vector)
    obj.save(update_fields=['embedding'])
    return vector


def _tech_overlap_score(project_techs: list[str], jd_techs: list[str]) -> float:
    """
    Jaccard-style technology overlap score between project tech stack and JD tech keywords.
    """
    if not project_techs or not jd_techs:
        return 0.0
    proj_set = {t.lower().strip() for t in project_techs}
    jd_set = {t.lower().strip() for t in jd_techs}
    intersection = proj_set & jd_set
    union = proj_set | jd_set
    return len(intersection) / len(union) if union else 0.0


def rank_projects(master_resume, jd) -> list[ProjectScore]:
    """
    Rank all projects in master_resume by relevance to jd.

    Scoring weights:
      60% semantic similarity (embedding cosine)
      40% technology overlap (Jaccard)
    """
    from resume.models import ResumeProject

    jd_text = f"{jd.role_title} {' '.join(jd.ats_keywords)} {' '.join(jd.tech_keywords)}"
    jd_vector = _get_or_compute_embedding(jd, jd_text)

    projects = ResumeProject.objects.filter(resume=master_resume).order_by('original_order')
    scored: list[ProjectScore] = []

    for project in projects:
        # Build project text: title + tech stack + all bullets
        bullets_text = ' '.join(
            b.original_text for b in project.bullets.all()
        )
        project_text = f"{project.title} {' '.join(project.tech_stack)} {bullets_text}"

        proj_vector = _get_or_compute_embedding(project, project_text)

        semantic = emb.cosine_similarity(jd_vector, proj_vector)
        tech_overlap = _tech_overlap_score(project.tech_stack, jd.tech_keywords)

        composite = (semantic * 0.6) + (tech_overlap * 0.4)
        scored.append(ProjectScore(
            project_id=project.id,
            title=project.title,
            semantic_score=round(semantic, 4),
            tech_overlap_score=round(tech_overlap, 4),
            composite_score=round(composite, 4),
        ))

    # Sort descending
    scored.sort(key=lambda x: x.composite_score, reverse=True)
    for rank, ps in enumerate(scored, 1):
        ps.rank = rank

    logger.info(f"Project ranking: {[(p.title, p.composite_score) for p in scored]}")
    return scored


def score_bullets(project, jd_vector: np.ndarray) -> dict[int, float]:
    """
    Score each bullet in a project by similarity to the JD vector.
    Returns {bullet_id: score}.
    """
    scores: dict[int, float] = {}
    for bullet in project.bullets.all():
        bvec = _get_or_compute_embedding(bullet, bullet.original_text)
        scores[bullet.id] = round(emb.cosine_similarity(jd_vector, bvec), 4)
    return scores


def score_skills(master_resume, jd) -> dict[str, float]:
    """
    Score each individual skill against the JD keywords.
    Returns {skill_name: score}.
    """
    from resume.models import ResumeSkill
    jd_techs_lower = {t.lower() for t in jd.tech_keywords + jd.required_skills}

    scores: dict[str, float] = {}
    for skill_row in ResumeSkill.objects.filter(resume=master_resume):
        for skill in skill_row.skills:
            skill_lower = skill.lower()
            if skill_lower in jd_techs_lower:
                scores[skill] = 1.0
            else:
                # Partial match using embedding similarity
                jd_kw_text = ' '.join(jd.ats_keywords[:20])
                skill_vec = emb.encode(skill)
                jd_vec = emb.encode(jd_kw_text)
                scores[skill] = round(emb.cosine_similarity(skill_vec, jd_vec), 4)
    return scores


def compute_full_similarity(master_resume, jd) -> SimilarityResult:
    """
    Master function: compute all similarity scores between master_resume and jd.
    """
    from resume.models import ResumeProject

    jd_text = f"{jd.role_title} {' '.join(jd.ats_keywords)}"
    jd_vector = _get_or_compute_embedding(jd, jd_text)

    # Resume-level similarity (all bullet texts concatenated)
    all_bullets = []
    for project in ResumeProject.objects.filter(resume=master_resume):
        for b in project.bullets.all():
            all_bullets.append(b.original_text)
    resume_text = ' '.join(all_bullets)
    resume_vec = emb.encode(resume_text)
    jd_resume_sim = emb.cosine_similarity(jd_vector, resume_vec)

    project_scores = rank_projects(master_resume, jd)
    skill_scores = score_skills(master_resume, jd)

    # Bullet scores (flat dict across all projects)
    bullet_scores: dict[int, float] = {}
    for project in ResumeProject.objects.filter(resume=master_resume):
        bullet_scores.update(score_bullets(project, jd_vector))

    return SimilarityResult(
        jd_resume_similarity=round(jd_resume_sim, 4),
        project_scores=project_scores,
        skill_scores=skill_scores,
        bullet_scores=bullet_scores,
    )
