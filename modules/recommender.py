"""Personalized course recommendation and 3-stage learning roadmap generator."""

from urllib.parse import quote_plus

from modules.database import get_connection, get_courses_for_skill


def _priority_for_gap(tier: str, gap_status: str) -> str:
    """Assign transparent learning priority based on skill tier and gap status."""
    if gap_status == "Missing" and tier == "Essential":
        return "High"
    if (gap_status == "Missing" and tier == "Intermediate") or (gap_status == "Partial" and tier == "Essential"):
        return "Medium"
    return "Low"


def _ensure_fallback_course(skill_name: str, tier: str) -> dict:
    """Ensure every missing or partial skill has a course record, with an accessible search fallback."""
    existing = get_courses_for_skill(skill_name)
    if existing:
        return existing[0]

    query = quote_plus(f"{skill_name} tutorial course")
    fallback_url = f"https://www.coursera.org/search?query={query}"
    alt_url = f"https://www.youtube.com/results?search_query={query}"
    level = "Beginner" if tier == "Essential" else tier
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO courses (
                skill_name, course_title, platform, url, duration, level,
                is_verified_url, pricing, alternative_platform, alternative_url
            )
            VALUES (?, ?, ?, ?, ?, ?, 0, 'Free Audit / Paid Certificate', 'YouTube Search', ?)
            ON CONFLICT(skill_name, course_title) DO NOTHING
            """,
            (skill_name, f"{skill_name} Complete Learning Track", "Coursera Search", fallback_url, "12 hours", level, alt_url),
        )
        row = conn.execute(
            "SELECT * FROM courses WHERE LOWER(skill_name) = LOWER(?) LIMIT 1",
            (skill_name,),
        ).fetchone()
        return dict(row)


def build_course_recommendations(analysis_result: dict) -> list[dict]:
    """Generate prioritized course recommendations for every missing and partially matching skill."""
    recommendations = []

    gap_items = [
        (item, "Missing") for item in analysis_result.get("missing_skills", [])
    ] + [
        (item, "Partial") for item in analysis_result.get("partial_skills", [])
    ]

    tier_rank = {"Essential": 1, "Intermediate": 2, "Advanced": 3}
    gap_items.sort(key=lambda pair: (0 if pair[1] == "Missing" else 1, tier_rank.get(pair[0]["tier"], 3), pair[0]["skill_name"]))

    for item, gap_status in gap_items:
        skill_name = item["skill_name"]
        tier = item["tier"]
        priority = _priority_for_gap(tier, gap_status)
        course = _ensure_fallback_course(skill_name, tier)

        recommendations.append(
            {
                "skill_name": skill_name,
                "tier": tier,
                "gap_status": gap_status,
                "priority_level": priority,
                "course_id": course["id"],
                "course_title": course["course_title"],
                "platform": course["platform"],
                "url": course["url"],
                "duration": course["duration"],
                "level": course["level"],
                "pricing": course.get("pricing", "Free"),
                "alternative_platform": course.get("alternative_platform", ""),
                "alternative_url": course.get("alternative_url", ""),
                "is_verified_url": course["is_verified_url"],
            }
        )

    return recommendations


def build_learning_roadmap(analysis_result: dict, role: dict) -> list[dict]:
    """
    Generate a 3-stage personalized learning roadmap:
      - Stage 1: Beginner (Fundamentals & missing Essential skills)
      - Stage 2: Intermediate (Hands-on practice, mini-projects & Intermediate/Partial gaps)
      - Stage 3: Advanced (Real-world capstone, Advanced skills & interview preparation)
    """
    roadmap = []
    role_title = role["title"]

    missing_essential = [s for s in analysis_result["missing_skills"] if s["tier"] == "Essential"]
    missing_intermediate = [s for s in analysis_result["missing_skills"] if s["tier"] == "Intermediate"]
    missing_advanced = [s for s in analysis_result["missing_skills"] if s["tier"] == "Advanced"]
    partial_skills = analysis_result["partial_skills"]

    # Stage 1: Beginner
    if missing_essential:
        for s in missing_essential:
            roadmap.append(
                {
                    "stage": "Stage 1: Beginner",
                    "skill_name": s["skill_name"],
                    "title": f"Master {s['skill_name']} Fundamentals",
                    "description": f"Learn core syntax, basic concepts, and foundational workflows in {s['skill_name']}. {s.get('description', '')}",
                    "deliverable": f"Complete beginner exercises and a 1-page cheat sheet on {s['skill_name']}.",
                    "estimated_hours": 10,
                }
            )
    else:
        roadmap.append(
            {
                "stage": "Stage 1: Beginner",
                "skill_name": "Core Review",
                "title": f"Consolidate {role_title} Essentials",
                "description": "You already cover the Essential skills! Review edge cases and set up a clean GitHub portfolio workspace.",
                "deliverable": "Organized GitHub repository documenting your foundational projects.",
                "estimated_hours": 4,
            }
        )

    # Stage 2: Intermediate
    for s in partial_skills:
        related_str = ", ".join(s.get("related_user_skills", [])) or "related tools"
        roadmap.append(
            {
                "stage": "Stage 2: Intermediate",
                "skill_name": s["skill_name"],
                "title": f"Bridge from {related_str} to {s['skill_name']}",
                "description": f"Leverage your existing background in {related_str} to build hands-on fluency in {s['skill_name']}.",
                "deliverable": f"Refactor an existing project or notebook to use {s['skill_name']} directly.",
                "estimated_hours": 8,
            }
        )

    for s in missing_intermediate:
        roadmap.append(
            {
                "stage": "Stage 2: Intermediate",
                "skill_name": s["skill_name"],
                "title": f"Build Hands-On Mini-Project with {s['skill_name']}",
                "description": f"Move beyond theory by applying {s['skill_name']} in practical engineering exercises. {s.get('description', '')}",
                "deliverable": f"Publish a working mini-project demonstrating {s['skill_name']} on GitHub.",
                "estimated_hours": 12,
            }
        )

    if not partial_skills and not missing_intermediate:
        roadmap.append(
            {
                "stage": "Stage 2: Intermediate",
                "skill_name": "Applied Practice",
                "title": f"Cross-Skill {role_title} Integration Lab",
                "description": "Combine your matched core and intermediate skills into an integrated multi-module project.",
                "deliverable": "End-to-end mini-project with clean README and unit tests.",
                "estimated_hours": 10,
            }
        )

    # Stage 3: Advanced
    for s in missing_advanced:
        roadmap.append(
            {
                "stage": "Stage 3: Advanced",
                "skill_name": s["skill_name"],
                "title": f"Apply {s['skill_name']} in a Real-World Project",
                "description": f"Implement production-grade patterns using {s['skill_name']} to stand out for {role_title} roles. {s.get('description', '')}",
                "deliverable": f"Deploy or benchmark a capstone feature showcasing {s['skill_name']}.",
                "estimated_hours": 14,
            }
        )

    roadmap.append(
        {
            "stage": "Stage 3: Advanced",
            "skill_name": "Interview Preparation",
            "title": f"{role_title} Capstone & Technical Interview Prep",
            "description": f"Synthesize your skills into one portfolio-ready {role_title} capstone project and practice role-specific technical & behavioral interviews.",
            "deliverable": "Complete 1 end-to-end capstone project + 5 timed mock interview problem sets.",
            "estimated_hours": 12,
        }
    )

    return roadmap
