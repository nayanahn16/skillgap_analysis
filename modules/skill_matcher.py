"""Explainable skill gap matching algorithm using exact canonical matching and evidence-backed skill relations."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from modules.nlp_extractor import normalize_skill_name
from modules.seed_data import RELATED_SKILL_MAP


def classify_readiness(coverage_percentage: float) -> str:
    """Map coverage percentage to transparent job readiness category."""
    if coverage_percentage <= 30.0:
        return "Beginner"
    if coverage_percentage <= 60.0:
        return "Developing"
    if coverage_percentage <= 80.0:
        return "Intermediate"
    return "Job Ready"


def _compute_supporting_similarity(required_label: str, related_labels: list[str]) -> float:
    """Compute supporting TF-IDF cosine similarity for already-verified related skills."""
    if not related_labels:
        return 0.0
    corpus = [required_label] + related_labels
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), lowercase=True)
    matrix = vectorizer.fit_transform(corpus)
    sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
    return float(sims.max())


def analyze_skill_gap(user_skills_input: list, role: dict) -> dict:
    """
    Compare user skills against a target job role's required skills.

    Formula:
        Coverage (%) = ((matched_count + 0.5 * partial_count) / total_required) * 100

    Evidence Rule:
        A skill is marked Partial ONLY when the user possesses a curated, domain-verified
        related skill in RELATED_SKILL_MAP with an explicit transferability rationale.
    """
    normalized_user_skills = []
    evidence_lookup = {}
    meta_lookup = {}
    seen_lower = set()

    for item in user_skills_input:
        if isinstance(item, dict):
            raw_name = item.get("skill_name", "")
            ev = item.get("evidence", "")
            meta = {
                "source": item.get("source", "manual"),
                "verified_by_assessment": int(item.get("verified_by_assessment") or 0),
                "assessment_score": item.get("assessment_score"),
                "proficiency_level": item.get("proficiency_level") or (
                    "Resume Extracted" if item.get("source") == "nlp" else "Self-Reported"
                ),
            }
        else:
            raw_name = str(item)
            ev = ""
            meta = {
                "source": "manual",
                "verified_by_assessment": 0,
                "assessment_score": None,
                "proficiency_level": "Self-Reported",
            }
        canonical, _ = normalize_skill_name(raw_name)
        if canonical and canonical.lower() not in seen_lower:
            seen_lower.add(canonical.lower())
            normalized_user_skills.append(canonical)
            evidence_lookup[canonical.lower()] = ev
            meta_lookup[canonical.lower()] = meta

    user_skill_lookup = {s.lower(): s for s in normalized_user_skills}
    required_skills = role.get("skills", [])

    matched_skills = []
    partial_skills = []
    missing_skills = []

    tier_stats = {
        "Essential": {"total": 0, "matched": 0, "partial": 0, "missing": 0},
        "Intermediate": {"total": 0, "matched": 0, "partial": 0, "missing": 0},
        "Advanced": {"total": 0, "matched": 0, "partial": 0, "missing": 0},
    }

    for req in required_skills:
        req_name = req["skill_name"]
        tier = req["tier"]
        category = req["category"]
        desc = req.get("description", "")

        tier_stats.setdefault(tier, {"total": 0, "matched": 0, "partial": 0, "missing": 0})
        tier_stats[tier]["total"] += 1

        req_low = req_name.lower()

        # 1. Exact canonical match (1.0 credit, unless an attempted assessment scored < 40% Beginner)
        if req_low in user_skill_lookup:
            user_ev = evidence_lookup.get(req_low)
            meta = meta_lookup.get(req_low, {})
            is_verified = bool(meta.get("verified_by_assessment"))
            a_score = meta.get("assessment_score")
            prof = meta.get("proficiency_level", "Self-Reported")
            provenance = (
                "Verified via Assessment"
                if is_verified
                else ("Resume Extracted" if meta.get("source") == "nlp" else "Self-Reported")
            )

            # Never treat unattempted (a_score is None) as failed; only flag if actually attempted and < 40%
            if a_score is not None and float(a_score) < 40.0 and not is_verified:
                partial_skills.append(
                    {
                        "skill_name": req_name,
                        "tier": tier,
                        "category": category,
                        "status": "Partial",
                        "credit": 0.5,
                        "related_user_skills": [user_skill_lookup[req_low]],
                        "similarity": round(float(a_score) / 100.0, 2),
                        "provenance": "Assessed (Needs Improvement)",
                        "proficiency_level": prof,
                        "assessment_score": a_score,
                        "reason": (
                            f"Knowledge gap identified: Attempted assessment scored {a_score}% ({prof}). "
                            "Review fundamentals and retake assessment."
                        ),
                        "description": desc,
                    }
                )
                tier_stats[tier]["partial"] += 1
                continue

            ev_note = f" ({user_ev})" if user_ev else ""
            matched_skills.append(
                {
                    "skill_name": req_name,
                    "tier": tier,
                    "category": category,
                    "status": "Matched",
                    "credit": 1.0,
                    "provenance": provenance,
                    "proficiency_level": prof,
                    "assessment_score": a_score,
                    "reason": f"Exact skill match ({provenance}): {user_skill_lookup[req_low]}{ev_note}.",
                    "description": desc,
                }
            )
            tier_stats[tier]["matched"] += 1
            continue

        # 2. Evidence-backed partial match ONLY (0.5 credit)
        related_evidence_map = RELATED_SKILL_MAP.get(req_name, {})
        matched_related = []
        evidence_reasons = []
        for rel_skill, rationale in related_evidence_map.items():
            if rel_skill.lower() in user_skill_lookup:
                canonical_rel = user_skill_lookup[rel_skill.lower()]
                matched_related.append(canonical_rel)
                evidence_reasons.append(f"{canonical_rel}: {rationale}")

        if matched_related:
            sim_score = _compute_supporting_similarity(f"{req_name} {desc}", matched_related)
            partial_skills.append(
                {
                    "skill_name": req_name,
                    "tier": tier,
                    "category": category,
                    "status": "Partial",
                    "credit": 0.5,
                    "related_user_skills": matched_related,
                    "similarity": round(max(sim_score, 0.55), 2),
                    "reason": f"Partial credit (0.5) via {', '.join(matched_related)} — {evidence_reasons[0]}",
                    "description": desc,
                }
            )
            tier_stats[tier]["partial"] += 1
        else:
            missing_skills.append(
                {
                    "skill_name": req_name,
                    "tier": tier,
                    "category": category,
                    "status": "Missing",
                    "credit": 0.0,
                    "reason": f"No exact or transferable skill found in your profile. Required at {tier} level.",
                    "description": desc,
                }
            )
            tier_stats[tier]["missing"] += 1

    total_required = len(required_skills)
    matched_count = len(matched_skills)
    partial_count = len(partial_skills)
    missing_count = len(missing_skills)

    if total_required > 0:
        coverage_percentage = round(((matched_count + 0.5 * partial_count) / total_required) * 100, 1)
    else:
        coverage_percentage = 0.0

    for tier_name, stats in tier_stats.items():
        t_total = stats["total"]
        stats["coverage_percentage"] = (
            round(((stats["matched"] + 0.5 * stats["partial"]) / t_total) * 100, 1) if t_total > 0 else 0.0
        )

    readiness_level = classify_readiness(coverage_percentage)
    explanation = (
        f"Formula: ({matched_count} matched + 0.5 × {partial_count} partial) / {total_required} required "
        f"= {coverage_percentage}% skill coverage ({readiness_level})."
    )

    return {
        "role_id": role["id"],
        "role_title": role["title"],
        "total_required": total_required,
        "matched_count": matched_count,
        "partial_count": partial_count,
        "missing_count": missing_count,
        "coverage_percentage": coverage_percentage,
        "readiness_level": readiness_level,
        "matched_skills": matched_skills,
        "partial_skills": partial_skills,
        "missing_skills": missing_skills,
        "tier_breakdown": tier_stats,
        "explanation": explanation,
        "user_skills_evaluated": normalized_user_skills,
    }
