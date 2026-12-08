"""Phase 3 engine: personalized project recommendations, learning roadmap, resources, and project tracker."""

from __future__ import annotations

import json
import re
from urllib.parse import urlparse

from modules.assessment_engine import get_user_assessment_analytics
from modules.database import (
    get_branch_skills,
    get_connection,
    get_latest_analysis_for_user,
    get_user_by_id,
    get_user_skills,
    now_iso,
    resolve_branch,
)

VALID_PROJECT_STATUSES = ("Not Started", "In Progress", "Completed")
VALID_DIFFICULTIES = ("Beginner", "Intermediate", "Advanced")
DIFFICULTY_ORDER = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def validate_http_url(url: str | None, require_github: bool = False) -> tuple[bool, str]:
    """Validate optional HTTP/HTTPS URL and reject unsafe or malformed links."""
    raw = (url or "").strip()
    if not raw:
        return True, ""

    if any(ch.isspace() for ch in raw):
        return False, "URL cannot contain spaces."

    parsed = urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "URL must start with http:// or https://."

    host = (parsed.hostname or "").lower()
    if not host or "." not in host:
        return False, "URL must include a valid domain name."

    if require_github:
        if host not in ("github.com", "www.github.com") and not host.endswith(".github.com"):
            return False, "GitHub link must use a github.com URL (for example, https://github.com/username/project)."
        if not parsed.path or parsed.path == "/":
            return False, "GitHub link should point to a profile or repository path on github.com."

    return True, raw


def _parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    except Exception:
        pass
    return []


def _normalize_token(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _skill_matches(a: str, b: str) -> bool:
    na = _normalize_token(a)
    nb = _normalize_token(b)
    if not na or not nb:
        return False
    return na == nb or na in nb.split() or nb in na.split() or (len(na) >= 4 and na in nb) or (len(nb) >= 4 and nb in na)


def _infer_academic_difficulty(semester: int | None, skills_count: int, avg_assessment: float | None) -> str:
    sem = int(semester or 6)
    if avg_assessment is not None:
        if avg_assessment < 55 and sem <= 4:
            return "Beginner"
        if avg_assessment >= 78 and sem >= 6 and skills_count >= 5:
            return "Advanced"
    if sem <= 3 or skills_count <= 2:
        return "Beginner"
    if sem >= 7 and skills_count >= 6:
        return "Advanced"
    return "Intermediate"


def _extract_skill_names(items: list | None) -> list[str]:
    names: list[str] = []
    for item in items or []:
        if isinstance(item, dict):
            val = (item.get("skill_name") or item.get("name") or "").strip()
        else:
            val = str(item or "").strip()
        if val and val not in names:
            names.append(val)
    return names


def build_student_recommendation_context(user: dict) -> dict:
    """Gather real Phase 1 profile, skill gap analysis, and Phase 2 assessment signals for a student."""
    user_id = user["id"]
    branch = resolve_branch(user.get("branch")) or {"code": "CSE", "name": "Computer Science Engineering", "short_label": "CSE"}
    branch_code = branch["code"]
    skills = get_user_skills(user_id)
    latest_analysis = get_latest_analysis_for_user(user_id)
    assessment_analytics = get_user_assessment_analytics(user_id)
    branch_skills_data = get_branch_skills(branch_code)

    skill_names = [s["skill_name"] for s in skills]
    skill_lower_map = {s["skill_name"].lower(): s for s in skills}
    verified_skills = [s["skill_name"] for s in skills if s.get("verified_by_assessment")]

    missing_skills = _extract_skill_names(latest_analysis["missing_skills"]) if latest_analysis else []
    partial_skills = _extract_skill_names(latest_analysis["partial_skills"]) if latest_analysis else []
    matched_skills = _extract_skill_names(latest_analysis["matched_skills"]) if latest_analysis else []

    weak_topics = [
        t for t in assessment_analytics.get("topic_summaries", [])
        if t.get("latest_score", 100) < 70
    ]
    strong_topics = [
        t for t in assessment_analytics.get("topic_summaries", [])
        if t.get("latest_score", 0) >= 70
    ]

    interests = [i.strip() for i in (user.get("career_interests") or "").split(",") if i.strip()]
    preferred_role = (user.get("preferred_role") or "").strip()
    if not preferred_role and latest_analysis:
        preferred_role = latest_analysis.get("role_title") or ""

    avg_score = assessment_analytics["average_score"] if assessment_analytics.get("total_attempts") else None
    target_difficulty = _infer_academic_difficulty(user.get("current_semester"), len(skills), avg_score)

    return {
        "user": user,
        "branch": branch,
        "branch_code": branch_code,
        "semester": int(user.get("current_semester") or 6),
        "target_difficulty": target_difficulty,
        "skills": skills,
        "skill_names": skill_names,
        "skill_lower_map": skill_lower_map,
        "verified_skills": verified_skills,
        "latest_analysis": latest_analysis,
        "missing_skills": missing_skills,
        "partial_skills": partial_skills,
        "matched_skills": matched_skills,
        "assessment_analytics": assessment_analytics,
        "weak_topics": weak_topics,
        "strong_topics": strong_topics,
        "career_interests": interests,
        "preferred_role": preferred_role,
        "branch_skills_flat": branch_skills_data.get("flat", []),
        "branch_skills_grouped": branch_skills_data.get("grouped", {}),
    }


def _score_project(project_row: dict, ctx: dict, saved_map: dict[int, dict]) -> dict:
    """Compute transparent deterministic recommendation score & reasons from real student signals."""
    req_skills = _parse_json_list(project_row["required_skills_json"])
    gain_skills = _parse_json_list(project_row["gained_skills_json"])
    tools = _parse_json_list(project_row["tools_json"])
    steps = _parse_json_list(project_row["implementation_steps_json"])
    career_tags = _parse_json_list(project_row["career_tags_json"])

    score = 0
    reasons: list[str] = []

    student_branch = ctx["branch_code"]
    proj_branch = project_row["branch_code"]
    if proj_branch == student_branch:
        score += 40
        reasons.append(f"Tailored for your {ctx['branch']['short_label']} branch")
    elif {proj_branch, student_branch}.issubset({"CSE", "ISE", "AI_DS"}):
        score += 20
        reasons.append(f"Cross-branch software/AI overlap with {ctx['branch']['short_label']}")

    # Difficulty alignment
    proj_diff = project_row["difficulty"]
    target_diff = ctx["target_difficulty"]
    if proj_diff == target_diff:
        score += 15
        reasons.append(f"Matches your Semester {ctx['semester']} {target_diff} readiness")
    elif abs(DIFFICULTY_ORDER.get(proj_diff, 2) - DIFFICULTY_ORDER.get(target_diff, 2)) == 1:
        score += 6

    # Missing & partial skills from Skill Gap Analysis
    all_proj_skills = req_skills + gain_skills
    gap_hits: list[str] = []
    for g in ctx["missing_skills"] + ctx["partial_skills"]:
        if any(_skill_matches(g, ps) for ps in all_proj_skills):
            if g not in gap_hits:
                gap_hits.append(g)
    if gap_hits:
        score += min(30, len(gap_hits) * 10)
        reasons.append(f"Builds missing/partial gap skill(s): {', '.join(gap_hits[:3])}")

    # Weak assessment topics from Phase 2
    weak_hits: list[str] = []
    for wt in ctx["weak_topics"]:
        topic_label = wt.get("topic_title", "")
        if any(_skill_matches(topic_label, ps) for ps in all_proj_skills) or _skill_matches(topic_label, project_row["title"]):
            weak_hits.append(f"{topic_label} ({wt.get('latest_score', 0)}%)")
    if weak_hits:
        score += min(24, len(weak_hits) * 12)
        reasons.append(f"Strengthens weak assessment area(s): {', '.join(weak_hits[:2])}")

    # Prerequisite skills student already knows
    matched_req = [rs for rs in req_skills if any(_skill_matches(rs, us) for us in ctx["skill_names"])]
    missing_to_learn = [s for s in all_proj_skills if not any(_skill_matches(s, us) for us in ctx["skill_names"])]
    # Deduplicate missing_to_learn preserving order
    dedup_missing: list[str] = []
    for s in missing_to_learn:
        if s not in dedup_missing:
            dedup_missing.append(s)

    if matched_req:
        score += min(18, len(matched_req) * 6)
        reasons.append(f"Leverages your existing skill(s): {', '.join(matched_req[:3])}")

    # Career interests & preferred job role match
    interest_terms = list(ctx["career_interests"])
    if ctx["preferred_role"]:
        interest_terms.append(ctx["preferred_role"])

    role_or_interest_hits: list[str] = []
    haystack = f"{project_row['title']} {project_row['short_description']} {' '.join(career_tags)}".lower()
    for term in interest_terms:
        norm = term.lower().strip()
        if not norm:
            continue
        if norm in haystack or any(_skill_matches(term, ct) for ct in career_tags):
            role_or_interest_hits.append(term)
    if role_or_interest_hits:
        score += 14
        reasons.append(f"Aligned with career focus: {', '.join(role_or_interest_hits[:2])}")

    if not reasons:
        reasons.append(f"Builds practical {project_row['branch_name']} engineering portfolio depth")

    saved_info = saved_map.get(project_row["id"])
    return {
        "id": project_row["id"],
        "slug": project_row["slug"],
        "title": project_row["title"],
        "short_description": project_row["short_description"],
        "branch_code": proj_branch,
        "branch_name": project_row["branch_name"],
        "branch_short": project_row["branch_short"],
        "difficulty": proj_diff,
        "required_skills": req_skills,
        "gained_skills": gain_skills,
        "tools": tools,
        "estimated_duration": project_row["estimated_duration"],
        "implementation_steps": steps,
        "expected_outcome": project_row["expected_outcome"],
        "career_tags": career_tags,
        "match_score": score,
        "is_recommended": score >= 45,
        "recommendation_reasons": reasons,
        "matched_skills": matched_req,
        "missing_to_learn": dedup_missing,
        "is_saved": saved_info is not None,
        "saved_project": saved_info,
    }


def recommend_projects_for_student(
    user: dict,
    branch_filter: str | None = None,
    difficulty_filter: str | None = None,
    search_query: str = "",
) -> dict:
    """Return personalized & filterable engineering projects for a student."""
    ctx = build_student_recommendation_context(user)

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT p.*, b.name AS branch_name, b.short_label AS branch_short
            FROM projects_catalog p
            LEFT JOIN engineering_branches b ON b.code = p.branch_code
            ORDER BY p.id ASC
            """
        ).fetchall()

        saved_rows = conn.execute(
            "SELECT * FROM student_projects WHERE user_id = ? AND catalog_project_id IS NOT NULL",
            (user["id"],),
        ).fetchall()

    saved_map = {row["catalog_project_id"]: dict(row) for row in saved_rows}
    all_scored = [_score_project(dict(r), ctx, saved_map) for r in rows]

    # Top recommended overall (independent of browse filters, for the highlighted strip)
    top_recommended = sorted(
        [p for p in all_scored if p["branch_code"] == ctx["branch_code"] or p["match_score"] >= 45],
        key=lambda x: (-x["match_score"], DIFFICULTY_ORDER.get(x["difficulty"], 2), x["title"]),
    )[:6]

    filtered = list(all_scored)
    if branch_filter and branch_filter != "ALL":
        resolved = resolve_branch(branch_filter)
        target_code = resolved["code"] if resolved else branch_filter
        filtered = [p for p in filtered if p["branch_code"] == target_code]

    if difficulty_filter and difficulty_filter in VALID_DIFFICULTIES:
        filtered = [p for p in filtered if p["difficulty"] == difficulty_filter]

    q = (search_query or "").strip().lower()
    if q:
        filtered = [
            p for p in filtered
            if q in p["title"].lower()
            or q in p["short_description"].lower()
            or any(q in s.lower() for s in p["required_skills"] + p["gained_skills"] + p["tools"])
        ]

    filtered.sort(key=lambda x: (-x["match_score"], DIFFICULTY_ORDER.get(x["difficulty"], 2), x["title"]))

    return {
        "context": ctx,
        "top_recommended": top_recommended,
        "projects": filtered,
        "total_catalog_count": len(all_scored),
    }


def get_project_by_id_or_slug(identifier: str, user: dict) -> dict | None:
    """Fetch a single catalog project by ID or slug along with personalized fit and matching resources."""
    ctx = build_student_recommendation_context(user)
    with get_connection() as conn:
        if str(identifier).isdigit():
            row = conn.execute(
                """
                SELECT p.*, b.name AS branch_name, b.short_label AS branch_short
                FROM projects_catalog p
                LEFT JOIN engineering_branches b ON b.code = p.branch_code
                WHERE p.id = ?
                """,
                (int(identifier),),
            ).fetchone()
        else:
            row = conn.execute(
                """
                SELECT p.*, b.name AS branch_name, b.short_label AS branch_short
                FROM projects_catalog p
                LEFT JOIN engineering_branches b ON b.code = p.branch_code
                WHERE p.slug = ?
                """,
                (str(identifier),),
            ).fetchone()

        if not row:
            return None

        saved_row = conn.execute(
            "SELECT * FROM student_projects WHERE user_id = ? AND catalog_project_id = ?",
            (user["id"], row["id"]),
        ).fetchone()
        saved_map = {row["id"]: dict(saved_row)} if saved_row else {}
        enriched = _score_project(dict(row), ctx, saved_map)

        # Fetch matching curated learning resources
        all_res = [dict(r) for r in conn.execute("SELECT * FROM learning_resources ORDER BY is_verified_url DESC, id ASC").fetchall()]

    target_skills = enriched["required_skills"] + enriched["gained_skills"]
    matched_resources = [
        r for r in all_res
        if any(_skill_matches(r["skill_topic"], sk) for sk in target_skills)
        or r["branch_code"] == enriched["branch_code"]
    ]
    # Rank exact skill topic hits first
    matched_resources.sort(
        key=lambda r: (
            0 if any(_skill_matches(r["skill_topic"], sk) for sk in target_skills) else 1,
            -int(r["is_verified_url"]),
            r["id"],
        )
    )
    enriched["related_resources"] = matched_resources[:6]
    enriched["context"] = ctx
    return enriched


def get_learning_resources(
    branch_code: str | None = None,
    topic: str | None = None,
    difficulty: str | None = None,
    resource_type: str | None = None,
    search_query: str = "",
) -> dict:
    """Query curated learning resources with transparent filter facets."""
    with get_connection() as conn:
        all_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM learning_resources ORDER BY is_verified_url DESC, platform ASC, title ASC"
            ).fetchall()
        ]

    filtered = list(all_rows)
    if branch_code and branch_code != "ALL":
        resolved = resolve_branch(branch_code)
        target_code = resolved["code"] if resolved else branch_code
        filtered = [r for r in filtered if r["branch_code"] in (target_code, "ALL")]

    if topic and topic != "ALL":
        filtered = [r for r in filtered if r["skill_topic"].lower() == topic.lower()]

    if difficulty and difficulty in VALID_DIFFICULTIES:
        filtered = [r for r in filtered if r["difficulty"] == difficulty]

    if resource_type and resource_type != "ALL":
        filtered = [r for r in filtered if r["resource_type"].lower() == resource_type.lower()]

    q = (search_query or "").strip().lower()
    if q:
        filtered = [
            r for r in filtered
            if q in r["title"].lower()
            or q in r["platform"].lower()
            or q in r["skill_topic"].lower()
        ]

    topics = sorted({r["skill_topic"] for r in all_rows})
    resource_types = sorted({r["resource_type"] for r in all_rows})
    return {
        "resources": filtered,
        "total_count": len(all_rows),
        "verified_count": sum(1 for r in filtered if r["is_verified_url"]),
        "unverified_count": sum(1 for r in filtered if not r["is_verified_url"]),
        "topics": topics,
        "resource_types": resource_types,
        "difficulties": list(VALID_DIFFICULTIES),
    }


def _find_resources_for_topic(topic_name: str, branch_code: str, all_resources: list[dict]) -> list[dict]:
    hits = [
        r for r in all_resources
        if _skill_matches(r["skill_topic"], topic_name) or _skill_matches(r["title"], topic_name)
    ]
    if not hits:
        hits = [r for r in all_resources if r["branch_code"] == branch_code][:2]
    hits.sort(key=lambda r: (-int(r["is_verified_url"]), r["id"]))
    return hits[:3]


def _classify_topic_level(topic_name: str, ctx: dict) -> str:
    """Assign Beginner / Intermediate / Advanced based on branch skill category and assessment performance."""
    # Check weak assessment score first
    for wt in ctx["weak_topics"]:
        if _skill_matches(wt["topic_title"], topic_name):
            return "Beginner" if wt["latest_score"] < 50 else "Intermediate"

    # Check branch skill metadata
    for bs in ctx["branch_skills_flat"]:
        if _skill_matches(bs["skill_name"], topic_name):
            cat = bs.get("skill_category", "")
            if cat in ("Fundamentals", "Soft Skills"):
                return "Beginner"
            if cat == "Advanced Skills":
                return "Advanced"
            return "Intermediate"

    low = topic_name.lower()
    advanced_keywords = (
        "mlops", "deep learning", "docker", "kubernetes", "cloud", "aws",
        "rtos", "vlsi", "fea", "ansys", "aspen", "cryptography", "architecture",
        "scada", "ethics", "system design",
    )
    beginner_keywords = (
        "python", "c", "sql", "html", "css", "git", "statistics",
        "thermodynamics", "surveying", "digital electronics", "circuit",
    )
    if any(kw in low for kw in advanced_keywords):
        return "Advanced"
    if any(kw in low for kw in beginner_keywords):
        return "Beginner"
    return "Intermediate"


def sync_student_learning_roadmap(user_id: int) -> None:
    """Generate or refresh personalized Beginner/Intermediate/Advanced roadmap topics while preserving completions."""
    user = get_user_by_id(user_id)
    if not user:
        return

    ctx = build_student_recommendation_context(user)
    with get_connection() as conn:
        all_resources = [dict(r) for r in conn.execute("SELECT * FROM learning_resources ORDER BY is_verified_url DESC, id ASC").fetchall()]
        existing_rows = [
            dict(r)
            for r in conn.execute("SELECT * FROM student_learning_topics WHERE user_id = ?", (user_id,)).fetchall()
        ]
        existing_by_key = {(r["level"], r["topic_name"].lower()): r for r in existing_rows}

    desired: list[dict] = []
    seen_topics_lower: set[str] = set()

    def add_topic(level: str, topic_name: str, why: str, duration: str, priority: int) -> None:
        key = topic_name.strip().lower()
        if not key or key in seen_topics_lower:
            return
        seen_topics_lower.add(key)
        matched_res = _find_resources_for_topic(topic_name, ctx["branch_code"], all_resources)
        desired.append(
            {
                "level": level,
                "topic_name": topic_name.strip(),
                "skill_name": topic_name.strip(),
                "why_important": why,
                "estimated_duration": duration,
                "recommended_resources_json": json.dumps(
                    [
                        {
                            "title": r["title"],
                            "platform": r["platform"],
                            "url": r["url"],
                            "resource_type": r["resource_type"],
                            "is_verified_url": r["is_verified_url"],
                        }
                        for r in matched_res
                    ]
                ),
                "priority_score": priority,
            }
        )

    # 1. Weak Phase 2 Assessment Topics (highest priority)
    for wt in ctx["weak_topics"]:
        score_val = wt.get("latest_score", 0)
        diff_label = wt.get("latest_difficulty") or wt.get("difficulty") or "technical"
        prof_label = wt.get("latest_proficiency") or "Assessed"
        level = "Beginner" if score_val < 50 else "Intermediate"
        add_topic(
            level,
            wt.get("topic_title", "Technical Topic"),
            f"Your recent {diff_label} assessment score was {score_val}% ({prof_label}). Strengthening this topic improves verification readiness.",
            "8–12 hours",
            95,
        )

    # 2. Missing & Partial Skills from Skill Gap Analysis
    role_label = ctx["preferred_role"] or (ctx["latest_analysis"]["role_title"] if ctx["latest_analysis"] else "your target role")
    for sk in ctx["missing_skills"]:
        lvl = _classify_topic_level(sk, ctx)
        dur = "10–14 hours" if lvl == "Beginner" else ("14–18 hours" if lvl == "Intermediate" else "18–24 hours")
        add_topic(
            lvl,
            sk,
            f"Identified as a missing skill for {role_label} in your latest Skill Gap Analysis.",
            dur,
            85,
        )

    for sk in ctx["partial_skills"]:
        lvl = _classify_topic_level(sk, ctx)
        add_topic(
            lvl,
            sk,
            f"Matched as a partial skill for {role_label}. Deepening hands-on practice turns partial credit into full readiness.",
            "8–12 hours",
            70,
        )

    # 3. Fill each level (Beginner, Intermediate, Advanced) cleanly from Branch Skill Matrix
    cat_to_level = {
        "Fundamentals": "Beginner",
        "Soft Skills": "Beginner",
        "Core Engineering Skills": "Intermediate",
        "Technical Tools": "Intermediate",
        "Advanced Skills": "Advanced",
    }
    counts_by_level = {"Beginner": 0, "Intermediate": 0, "Advanced": 0}
    for d in desired:
        counts_by_level[d["level"]] += 1

    strong_names = {t["topic_title"].lower() for t in ctx["strong_topics"] if t.get("latest_score", 0) >= 85}

    for bs in ctx["branch_skills_flat"]:
        cat_label = bs.get("skill_category", "Core Engineering Skills")
        if cat_label == "Soft Skills":
            continue
        lvl = cat_to_level.get(cat_label, "Intermediate")
        if counts_by_level[lvl] >= 4:
            continue
        sk_name = bs["skill_name"]
        if lvl != "Advanced" and sk_name.lower() in strong_names:
            continue
        already_has = any(_skill_matches(sk_name, us) for us in ctx["skill_names"])
        if already_has and lvl == "Beginner" and counts_by_level[lvl] >= 2:
            continue
        why = f"Important {cat_label.lower()} skill for {ctx['branch']['name']} students preparing for {role_label}."
        dur = "10–14 hours" if lvl == "Beginner" else ("15–20 hours" if lvl == "Intermediate" else "20–25 hours")
        before = len(desired)
        add_topic(lvl, sk_name, why, dur, 55 if lvl != "Advanced" else 50)
        if len(desired) > before:
            counts_by_level[lvl] += 1

    # Sync safely with SQLite while keeping all completion flags intact
    desired_keys = {(d["level"], d["topic_name"].lower()) for d in desired}
    with get_connection() as conn:
        for (lvl, t_low), ex in existing_by_key.items():
            if (lvl, t_low) not in desired_keys and not ex["is_completed"]:
                conn.execute("DELETE FROM student_learning_topics WHERE id = ?", (ex["id"],))

        for idx, item in enumerate(desired, start=1):
            conn.execute(
                """
                INSERT INTO student_learning_topics (
                    user_id, level, topic_name, skill_name, why_important,
                    estimated_duration, recommended_resources_json, priority_score,
                    sort_order, is_completed
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                ON CONFLICT(user_id, level, topic_name) DO UPDATE SET
                    skill_name = excluded.skill_name,
                    why_important = excluded.why_important,
                    estimated_duration = excluded.estimated_duration,
                    recommended_resources_json = excluded.recommended_resources_json,
                    priority_score = excluded.priority_score,
                    sort_order = excluded.sort_order
                """,
                (
                    user_id,
                    item["level"],
                    item["topic_name"],
                    item["skill_name"],
                    item["why_important"],
                    item["estimated_duration"],
                    item["recommended_resources_json"],
                    item["priority_score"],
                    idx,
                ),
            )


def get_student_learning_roadmap(user_id: int) -> dict:
    """Return synchronized personalized Beginner/Intermediate/Advanced learning roadmap and completion stats."""
    user = get_user_by_id(user_id)
    if not user:
        return {"levels": {}, "total_topics": 0, "completed_topics": 0, "progress_percentage": 0.0}

    sync_student_learning_roadmap(user_id)
    ctx = build_student_recommendation_context(user)

    with get_connection() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT * FROM student_learning_topics
                WHERE user_id = ?
                ORDER BY sort_order ASC, id ASC
                """,
                (user_id,),
            ).fetchall()
        ]

    levels: dict[str, dict] = {}
    for lvl in VALID_DIFFICULTIES:
        items = []
        for r in rows:
            if r["level"] == lvl:
                r["resources"] = _parse_resource_dicts(r.get("recommended_resources_json"))
                low_why = (r.get("why_important") or "").lower()
                if "assessment score" in low_why:
                    r["source_tag"] = "Assessment Gap"
                elif "missing skill" in low_why:
                    r["source_tag"] = "Skill Gap (Missing)"
                elif "partial skill" in low_why:
                    r["source_tag"] = "Skill Gap (Partial)"
                else:
                    r["source_tag"] = f"{ctx['branch']['short_label']} Track"
                items.append(r)
        comp = sum(1 for i in items if i["is_completed"])
        tot = len(items)
        pct = round((comp / tot) * 100.0, 1) if tot else 0.0
        levels[lvl] = {
            "items": items,
            "completed": comp,
            "total": tot,
            "percentage": pct,
        }

    total_topics = len(rows)
    completed_topics = sum(1 for r in rows if r["is_completed"])
    progress_percentage = round((completed_topics / total_topics) * 100.0, 1) if total_topics else 0.0

    return {
        "context": ctx,
        "levels": levels,
        "total_topics": total_topics,
        "completed_topics": completed_topics,
        "progress_percentage": progress_percentage,
    }


def _parse_resource_dicts(raw: str | None) -> list[dict]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
    except Exception:
        pass
    return []


def toggle_student_learning_topic(topic_id: int, user_id: int, is_completed: bool) -> dict | None:
    """Persist completion toggle for a student's personalized learning topic."""
    completed_at = now_iso() if is_completed else None
    with get_connection() as conn:
        cur = conn.execute(
            """
            UPDATE student_learning_topics
            SET is_completed = ?, completed_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (1 if is_completed else 0, completed_at, topic_id, user_id),
        )
        if cur.rowcount == 0:
            return None
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT level, is_completed FROM student_learning_topics WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        ]

    total = len(rows)
    completed = sum(1 for r in rows if r["is_completed"])
    pct = round((completed / total) * 100.0, 1) if total else 0.0
    level_stats = {}
    for lvl in VALID_DIFFICULTIES:
        sub = [r for r in rows if r["level"] == lvl]
        sc = sum(1 for r in sub if r["is_completed"])
        st = len(sub)
        level_stats[lvl] = {
            "completed": sc,
            "total": st,
            "percentage": round((sc / st) * 100.0, 1) if st else 0.0,
        }
    return {
        "topic_id": topic_id,
        "is_completed": is_completed,
        "completed_at": completed_at,
        "total_topics": total,
        "completed_topics": completed,
        "progress_percentage": pct,
        "levels": level_stats,
    }


# ---------------------------------------------------------------------------
# My Projects Tracker (Strictly isolated per user_id)
# ---------------------------------------------------------------------------

def get_student_projects_with_stats(user_id: int) -> dict:
    """Return a student's saved/custom projects and completion metrics."""
    with get_connection() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                """
                SELECT sp.*, pc.slug AS catalog_slug, pc.short_description AS catalog_description,
                       pc.estimated_duration AS catalog_duration
                FROM student_projects sp
                LEFT JOIN projects_catalog pc ON pc.id = sp.catalog_project_id
                WHERE sp.user_id = ?
                ORDER BY
                    CASE sp.status WHEN 'In Progress' THEN 1 WHEN 'Not Started' THEN 2 ELSE 3 END,
                    sp.updated_at DESC,
                    sp.id DESC
                """,
                (user_id,),
            ).fetchall()
        ]

    total = len(rows)
    not_started = sum(1 for r in rows if r["status"] == "Not Started")
    in_progress = sum(1 for r in rows if r["status"] == "In Progress")
    completed = sum(1 for r in rows if r["status"] == "Completed")
    completion_percentage = round((completed / total) * 100.0, 1) if total else 0.0

    return {
        "projects": rows,
        "stats": {
            "total": total,
            "not_started": not_started,
            "in_progress": in_progress,
            "completed": completed,
            "completion_percentage": completion_percentage,
        },
    }


def save_project_for_student(user_id: int, catalog_project_id: int) -> tuple[bool, str, int | None]:
    """Bookmark a recommended catalog project into the active student's My Projects list."""
    with get_connection() as conn:
        proj = conn.execute("SELECT * FROM projects_catalog WHERE id = ?", (catalog_project_id,)).fetchone()
        if not proj:
            return False, "Selected project was not found in the catalog.", None

        existing = conn.execute(
            "SELECT id FROM student_projects WHERE user_id = ? AND catalog_project_id = ?",
            (user_id, catalog_project_id),
        ).fetchone()
        if existing:
            return True, f"'{proj['title']}' is already in your My Projects tracker.", existing["id"]

        techs = _parse_json_list(proj["required_skills_json"]) + _parse_json_list(proj["tools_json"])
        dedup_techs: list[str] = []
        for t in techs:
            if t not in dedup_techs:
                dedup_techs.append(t)

        now = now_iso()
        cur = conn.execute(
            """
            INSERT INTO student_projects (
                user_id, catalog_project_id, title, description, branch_code, difficulty,
                status, notes, github_url, technologies_used, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Not Started', '', '', ?, ?, ?)
            """,
            (
                user_id,
                catalog_project_id,
                proj["title"],
                proj["short_description"],
                proj["branch_code"],
                proj["difficulty"],
                ", ".join(dedup_techs[:8]),
                now,
                now,
            ),
        )
        return True, f"Saved '{proj['title']}' to My Projects!", cur.lastrowid


def add_custom_project_for_student(
    user_id: int,
    title: str,
    branch_code: str,
    difficulty: str,
    description: str = "",
    technologies_used: str = "",
    status: str = "Not Started",
    github_url: str = "",
    notes: str = "",
) -> tuple[bool, str, int | None]:
    """Create a custom engineering project owned strictly by user_id."""
    clean_title = (title or "").strip()
    if not clean_title:
        return False, "Project title is required.", None

    clean_status = status if status in VALID_PROJECT_STATUSES else "Not Started"
    clean_diff = difficulty if difficulty in VALID_DIFFICULTIES else "Intermediate"
    resolved = resolve_branch(branch_code)
    clean_branch = resolved["code"] if resolved else "OTHER"

    ok_url, url_or_err = validate_http_url(github_url, require_github=True)
    if not ok_url:
        return False, url_or_err, None

    now = now_iso()
    started_at = now if clean_status in ("In Progress", "Completed") else None
    completed_at = now if clean_status == "Completed" else None

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO student_projects (
                user_id, catalog_project_id, title, description, branch_code, difficulty,
                status, notes, github_url, technologies_used, started_at, completed_at, created_at, updated_at
            )
            VALUES (?, NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                clean_title,
                (description or "").strip(),
                clean_branch,
                clean_diff,
                clean_status,
                (notes or "").strip(),
                url_or_err,
                (technologies_used or "").strip(),
                started_at,
                completed_at,
                now,
                now,
            ),
        )
        return True, f"Added custom project '{clean_title}' to My Projects.", cur.lastrowid


def update_student_project(
    project_id: int,
    user_id: int,
    status: str,
    notes: str = "",
    github_url: str = "",
    technologies_used: str = "",
) -> tuple[bool, str]:
    """Update status, notes, GitHub URL, or technologies on a student-owned project."""
    if status not in VALID_PROJECT_STATUSES:
        return False, "Invalid project status selected."

    ok_url, url_or_err = validate_http_url(github_url, require_github=True)
    if not ok_url:
        return False, url_or_err

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id, title, started_at, completed_at FROM student_projects WHERE id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchone()
        if not existing:
            return False, "Project not found in your account."

        now = now_iso()
        started_at = existing["started_at"] or (now if status in ("In Progress", "Completed") else None)
        if status == "Completed":
            completed_at = existing["completed_at"] or now
        else:
            completed_at = None

        conn.execute(
            """
            UPDATE student_projects
            SET status = ?, notes = ?, github_url = ?, technologies_used = ?,
                started_at = ?, completed_at = ?, updated_at = ?
            WHERE id = ? AND user_id = ?
            """,
            (
                status,
                (notes or "").strip(),
                url_or_err,
                (technologies_used or "").strip(),
                started_at,
                completed_at,
                now,
                project_id,
                user_id,
            ),
        )
        return True, f"Updated '{existing['title']}' ({status})."


def delete_student_project(project_id: int, user_id: int) -> bool:
    """Remove a project owned by user_id from their My Projects tracker."""
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM student_projects WHERE id = ? AND user_id = ?",
            (project_id, user_id),
        )
        return cur.rowcount > 0
