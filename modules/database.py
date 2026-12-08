"""SQLite database initialization and data access helpers."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "skill_gap.db")


def get_db_path() -> str:
    """Return the configured SQLite database file path."""
    os.makedirs(DB_DIR, exist_ok=True)
    return DB_PATH


@contextmanager
def get_connection():
    """Yield a SQLite connection with row access by column name and foreign keys enabled."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all required tables and indexes if they do not already exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                college TEXT DEFAULT '',
                branch TEXT DEFAULT 'Computer Science Engineering (CSE)',
                current_semester INTEGER DEFAULT 6,
                graduation_year INTEGER DEFAULT 2026,
                career_interests TEXT DEFAULT '',
                preferred_career_path TEXT DEFAULT '',
                target_role_id INTEGER,
                profile_completed_at TEXT DEFAULT '',
                updated_at TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resumes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                original_filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                word_count INTEGER DEFAULT 0,
                uploaded_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                resume_id INTEGER,
                skill_name TEXT NOT NULL,
                category TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'nlp',
                confidence REAL NOT NULL DEFAULT 1.0,
                evidence TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                UNIQUE(user_id, skill_name),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS job_roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                avg_timeline_weeks INTEGER DEFAULT 12,
                icon TEXT DEFAULT 'bi-briefcase'
            );

            CREATE TABLE IF NOT EXISTS role_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                tier TEXT NOT NULL CHECK(tier IN ('Essential', 'Intermediate', 'Advanced')),
                category TEXT NOT NULL,
                weight REAL NOT NULL DEFAULT 1.0,
                description TEXT DEFAULT '',
                UNIQUE(role_id, skill_name),
                FOREIGN KEY (role_id) REFERENCES job_roles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS courses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill_name TEXT NOT NULL,
                course_title TEXT NOT NULL,
                platform TEXT NOT NULL,
                url TEXT NOT NULL,
                duration TEXT NOT NULL,
                level TEXT NOT NULL,
                pricing TEXT NOT NULL DEFAULT 'Free',
                alternative_platform TEXT NOT NULL DEFAULT '',
                alternative_url TEXT NOT NULL DEFAULT '',
                is_verified_url INTEGER NOT NULL DEFAULT 1,
                UNIQUE(skill_name, course_title)
            );

            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                resume_id INTEGER,
                role_id INTEGER NOT NULL,
                total_required INTEGER NOT NULL,
                matched_count INTEGER NOT NULL,
                partial_count INTEGER NOT NULL,
                missing_count INTEGER NOT NULL,
                coverage_percentage REAL NOT NULL,
                readiness_level TEXT NOT NULL,
                matched_json TEXT NOT NULL,
                partial_json TEXT NOT NULL,
                missing_json TEXT NOT NULL,
                tier_breakdown_json TEXT NOT NULL,
                explanation TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE SET NULL,
                FOREIGN KEY (role_id) REFERENCES job_roles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS analysis_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                skill_name TEXT NOT NULL,
                course_id INTEGER NOT NULL,
                priority_level TEXT NOT NULL,
                gap_status TEXT NOT NULL,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE,
                FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS roadmap_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_id INTEGER NOT NULL,
                stage TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                deliverable TEXT NOT NULL,
                estimated_hours INTEGER NOT NULL DEFAULT 8,
                sort_order INTEGER NOT NULL DEFAULT 1,
                is_completed INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS engineering_branches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT UNIQUE NOT NULL,
                short_label TEXT NOT NULL,
                description TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS branch_career_paths (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_code TEXT NOT NULL,
                role_id INTEGER,
                career_title TEXT NOT NULL,
                description TEXT NOT NULL,
                is_primary INTEGER NOT NULL DEFAULT 1,
                UNIQUE(branch_code, career_title),
                FOREIGN KEY (role_id) REFERENCES job_roles(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS branch_skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_code TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                skill_category TEXT NOT NULL CHECK(
                    skill_category IN (
                        'Fundamentals',
                        'Core Engineering Skills',
                        'Technical Tools',
                        'Advanced Skills',
                        'Soft Skills'
                    )
                ),
                description TEXT DEFAULT '',
                UNIQUE(branch_code, skill_name)
            );

            CREATE TABLE IF NOT EXISTS assessment_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                mapped_skill_name TEXT NOT NULL,
                description TEXT NOT NULL,
                icon TEXT NOT NULL DEFAULT 'bi-patch-check'
            );

            CREATE TABLE IF NOT EXISTS branch_assessment_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                branch_code TEXT NOT NULL,
                topic_id INTEGER NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 1,
                UNIQUE(branch_code, topic_id),
                FOREIGN KEY (topic_id) REFERENCES assessment_topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS assessment_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL,
                difficulty TEXT NOT NULL CHECK(difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
                question_text TEXT NOT NULL,
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT NOT NULL,
                option_d TEXT NOT NULL,
                correct_option TEXT NOT NULL CHECK(correct_option IN ('A', 'B', 'C', 'D')),
                explanation TEXT NOT NULL,
                UNIQUE(topic_id, difficulty, question_text),
                FOREIGN KEY (topic_id) REFERENCES assessment_topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS assessment_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic_id INTEGER NOT NULL,
                difficulty TEXT NOT NULL CHECK(difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
                status TEXT NOT NULL DEFAULT 'in_progress' CHECK(status IN ('in_progress', 'completed')),
                question_ids_json TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_count INTEGER NOT NULL DEFAULT 0,
                incorrect_count INTEGER NOT NULL DEFAULT 0,
                score_percentage REAL NOT NULL DEFAULT 0.0,
                proficiency_level TEXT NOT NULL DEFAULT 'Unattempted',
                time_taken_seconds INTEGER NOT NULL DEFAULT 0,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (topic_id) REFERENCES assessment_topics(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS assessment_responses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt_id INTEGER NOT NULL,
                question_id INTEGER NOT NULL,
                selected_option TEXT,
                is_correct INTEGER NOT NULL DEFAULT 0,
                UNIQUE(attempt_id, question_id),
                FOREIGN KEY (attempt_id) REFERENCES assessment_attempts(id) ON DELETE CASCADE,
                FOREIGN KEY (question_id) REFERENCES assessment_questions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS projects_catalog (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                short_description TEXT NOT NULL,
                branch_code TEXT NOT NULL,
                difficulty TEXT NOT NULL CHECK(difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
                required_skills_json TEXT NOT NULL,
                gained_skills_json TEXT NOT NULL,
                tools_json TEXT NOT NULL,
                estimated_duration TEXT NOT NULL,
                implementation_steps_json TEXT NOT NULL,
                expected_outcome TEXT NOT NULL,
                career_tags_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS student_projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                catalog_project_id INTEGER,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                branch_code TEXT NOT NULL DEFAULT 'CSE',
                difficulty TEXT NOT NULL DEFAULT 'Intermediate' CHECK(difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
                status TEXT NOT NULL DEFAULT 'Not Started' CHECK(status IN ('Not Started', 'In Progress', 'Completed')),
                technologies_used TEXT NOT NULL DEFAULT '',
                github_url TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                started_at TEXT,
                completed_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(user_id, catalog_project_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (catalog_project_id) REFERENCES projects_catalog(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS learning_resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                platform TEXT NOT NULL,
                branch_code TEXT NOT NULL DEFAULT 'ALL',
                skill_topic TEXT NOT NULL,
                resource_type TEXT NOT NULL CHECK(resource_type IN ('Course', 'Video', 'Tutorial', 'Documentation')),
                difficulty TEXT NOT NULL CHECK(difficulty IN ('Beginner', 'Intermediate', 'Advanced')),
                url TEXT NOT NULL,
                is_verified_url INTEGER NOT NULL DEFAULT 1,
                estimated_duration TEXT NOT NULL DEFAULT 'Self-paced',
                UNIQUE(title, platform, url)
            );

            CREATE TABLE IF NOT EXISTS student_learning_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                level TEXT NOT NULL CHECK(level IN ('Beginner', 'Intermediate', 'Advanced')),
                topic_name TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                why_important TEXT NOT NULL,
                estimated_duration TEXT NOT NULL,
                recommended_resources_json TEXT NOT NULL,
                priority_score INTEGER NOT NULL DEFAULT 50,
                is_completed INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT,
                sort_order INTEGER NOT NULL DEFAULT 1,
                UNIQUE(user_id, level, topic_name),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )

        # Safe non-destructive migrations for existing SQLite databases
        _ensure_column(conn, "users", "current_semester", "INTEGER DEFAULT 6")
        _ensure_column(conn, "users", "career_interests", "TEXT DEFAULT ''")
        _ensure_column(conn, "users", "preferred_career_path", "TEXT DEFAULT ''")
        _ensure_column(conn, "users", "profile_completed_at", "TEXT DEFAULT ''")
        _ensure_column(conn, "users", "updated_at", "TEXT DEFAULT ''")
        _ensure_column(conn, "user_skills", "evidence", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "user_skills", "proficiency_level", "TEXT NOT NULL DEFAULT 'Self-Reported'")
        _ensure_column(conn, "user_skills", "verified_by_assessment", "INTEGER NOT NULL DEFAULT 0")
        _ensure_column(conn, "user_skills", "assessment_score", "REAL")
        _ensure_column(conn, "courses", "pricing", "TEXT NOT NULL DEFAULT 'Free'")
        _ensure_column(conn, "courses", "alternative_platform", "TEXT NOT NULL DEFAULT ''")
        _ensure_column(conn, "courses", "alternative_url", "TEXT NOT NULL DEFAULT ''")

        # Keep Resume Extracted vs Self-Reported distinction accurate on existing rows
        conn.execute(
            """
            UPDATE user_skills
            SET proficiency_level = 'Resume Extracted'
            WHERE source = 'nlp' AND verified_by_assessment = 0 AND proficiency_level = 'Self-Reported'
            """
        )


def _ensure_column(conn, table: str, column: str, definition: str):
    """Add a column to an existing table if missing without touching existing rows."""
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def now_iso() -> str:
    """Return current UTC-naive ISO timestamp formatted nicely."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_all_users():
    """Return all student profiles ordered by creation."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


def get_user_by_id(user_id: int):
    """Return a user dict by id, or the first user if not found."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row is None:
            row = conn.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1").fetchone()
        return dict(row) if row else None


def create_user(
    name: str,
    email: str,
    college: str = "",
    branch: str = "Computer Science Engineering (CSE)",
    graduation_year: int = 2026,
    current_semester: int = 6,
    career_interests: str = "",
    preferred_career_path: str = "",
) -> int:
    """Insert a new user or return existing user's id if email exists (avoids duplicate records)."""
    with get_connection() as conn:
        existing = conn.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),)).fetchone()
        if existing:
            return existing["id"]
        ts = now_iso()
        cur = conn.execute(
            """
            INSERT INTO users (
                name, email, college, branch, current_semester, graduation_year,
                career_interests, preferred_career_path, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                email.strip(),
                college.strip(),
                branch.strip(),
                int(current_semester),
                int(graduation_year),
                career_interests.strip(),
                preferred_career_path.strip(),
                ts,
                ts,
            ),
        )
        return cur.lastrowid


def update_student_profile(
    user_id: int,
    name: str,
    email: str,
    college: str,
    branch: str,
    current_semester: int,
    graduation_year: int,
    career_interests: str,
    preferred_career_path: str,
    target_role_id: int | None = None,
) -> tuple[bool, str]:
    """Update an existing student profile safely without duplicating records."""
    clean_email = email.strip()
    with get_connection() as conn:
        conflict = conn.execute(
            "SELECT id FROM users WHERE LOWER(email) = LOWER(?) AND id != ?",
            (clean_email, user_id),
        ).fetchone()
        if conflict:
            return False, f"Email '{clean_email}' is already used by another student profile."

        ts = now_iso()
        conn.execute(
            """
            UPDATE users
            SET name = ?, email = ?, college = ?, branch = ?, current_semester = ?,
                graduation_year = ?, career_interests = ?, preferred_career_path = ?,
                target_role_id = COALESCE(?, target_role_id),
                profile_completed_at = COALESCE(NULLIF(profile_completed_at, ''), ?),
                updated_at = ?
            WHERE id = ?
            """,
            (
                name.strip(),
                clean_email,
                college.strip(),
                branch.strip(),
                int(current_semester),
                int(graduation_year),
                career_interests.strip(),
                preferred_career_path.strip(),
                target_role_id,
                ts,
                ts,
                user_id,
            ),
        )
    return True, "Student profile updated successfully."


def calculate_profile_completion(user: dict, skills: list[dict]) -> dict:
    """Calculate transparent profile completion percentage from stored student fields."""
    if not user:
        return {"percentage": 0, "completed_count": 0, "total_count": 9, "missing_fields": []}

    checks = [
        ("Full Name", bool((user.get("name") or "").strip())),
        ("Email Address", bool((user.get("email") or "").strip())),
        ("Engineering College", bool((user.get("college") or "").strip())),
        ("Engineering Branch", bool((user.get("branch") or "").strip())),
        ("Current Semester", bool(user.get("current_semester"))),
        ("Graduation Year", bool(user.get("graduation_year"))),
        ("Technical Skills", len(skills) > 0),
        ("Career Interests", bool((user.get("career_interests") or "").strip())),
        ("Preferred Job Role", bool(user.get("target_role_id") or (user.get("preferred_career_path") or "").strip())),
    ]
    completed = sum(1 for _, ok in checks if ok)
    total = len(checks)
    pct = round((completed / total) * 100) if total > 0 else 0
    missing = [label for label, ok in checks if not ok]
    return {
        "percentage": pct,
        "completed_count": completed,
        "total_count": total,
        "missing_fields": missing,
    }


def get_all_branches() -> list[dict]:
    """Return all supported engineering branches."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM engineering_branches ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


def resolve_branch(branch_value: str | None) -> dict | None:
    """Resolve an engineering branch by exact code, name, or common alias."""
    if not branch_value:
        return None
    val = branch_value.strip().lower()
    alias_map = {
        "computer science & engineering": "CSE",
        "computer science engineering (cse)": "CSE",
        "cse": "CSE",
        "information science & engineering": "ISE",
        "information science (ise)": "ISE",
        "ise": "ISE",
        "artificial intelligence and data science (ai & ds)": "AI_DS",
        "ai & ds": "AI_DS",
        "ai_ds": "AI_DS",
        "electronics and communication engineering (ece)": "ECE",
        "ece": "ECE",
        "electrical and electronics engineering (eee)": "EEE",
        "eee": "EEE",
        "mechanical engineering": "MECH",
        "mech": "MECH",
        "civil engineering": "CIVIL",
        "civil": "CIVIL",
        "chemical engineering": "CHEM",
        "chem": "CHEM",
        "other": "OTHER",
    }
    code = alias_map.get(val)
    with get_connection() as conn:
        if code:
            row = conn.execute("SELECT * FROM engineering_branches WHERE code = ?", (code,)).fetchone()
            if row:
                return dict(row)
        row = conn.execute(
            "SELECT * FROM engineering_branches WHERE LOWER(code) = ? OR LOWER(name) = ? OR LOWER(short_label) = ?",
            (val, val, val),
        ).fetchone()
        if row:
            return dict(row)
        fallback = conn.execute("SELECT * FROM engineering_branches WHERE code = 'OTHER'").fetchone()
        return dict(fallback) if fallback else None


def get_career_paths_for_branch(branch_code: str) -> list[dict]:
    """Return curated career paths recommended for a given engineering branch."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT bcp.*, jr.slug AS role_slug, jr.title AS role_title, jr.icon AS role_icon,
                   jr.avg_timeline_weeks,
                   (SELECT COUNT(*) FROM role_skills rs WHERE rs.role_id = jr.id) AS skill_count
            FROM branch_career_paths bcp
            LEFT JOIN job_roles jr ON bcp.role_id = jr.id
            WHERE bcp.branch_code = ?
            ORDER BY bcp.is_primary DESC, bcp.id ASC
            """,
            (branch_code,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_all_branch_career_paths_map() -> dict[str, list[dict]]:
    """Return a mapping of branch_code -> career path list for dynamic UI switching."""
    branches = get_all_branches()
    return {b["code"]: get_career_paths_for_branch(b["code"]) for b in branches}


def get_branch_skills(branch_code: str) -> dict:
    """Return curated branch-specific skills grouped into the 5 official categories."""
    categories = [
        "Fundamentals",
        "Core Engineering Skills",
        "Technical Tools",
        "Advanced Skills",
        "Soft Skills",
    ]
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM branch_skills
            WHERE branch_code = ?
            ORDER BY id ASC
            """,
            (branch_code,),
        ).fetchall()
    flat = [dict(r) for r in rows]
    grouped = {cat: [] for cat in categories}
    for item in flat:
        grouped.setdefault(item["skill_category"], []).append(item)
    return {"flat": flat, "grouped": grouped}


def get_all_branch_skills_map() -> dict[str, dict]:
    """Return branch_code -> grouped branch skills for all branches."""
    branches = get_all_branches()
    return {b["code"]: get_branch_skills(b["code"])["grouped"] for b in branches}


def update_user_target_role(user_id: int, role_id: int):
    """Persist user's latest selected target job role."""
    with get_connection() as conn:
        conn.execute("UPDATE users SET target_role_id = ? WHERE id = ?", (role_id, user_id))


def save_resume(user_id: int, filename: str, original_filename: str, file_type: str, raw_text: str) -> int:
    """Store an uploaded or pasted resume record and return its id."""
    word_count = len(raw_text.split())
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO resumes (user_id, filename, original_filename, file_type, raw_text, word_count, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, filename, original_filename, file_type, raw_text, word_count, now_iso()),
        )
        return cur.lastrowid


def get_latest_resume(user_id: int):
    """Return the most recent resume uploaded by the user."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM resumes WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None


def get_user_resumes(user_id: int):
    """Return resume upload history for a user."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, user_id, filename, original_filename, file_type, word_count, uploaded_at FROM resumes WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def replace_user_skills_from_resume(user_id: int, resume_id: int, skills: list[dict], preserve_manual: bool = True):
    """Save extracted skills for a user, preserving manual and assessment-verified skills."""
    with get_connection() as conn:
        if preserve_manual:
            conn.execute(
                "DELETE FROM user_skills WHERE user_id = ? AND source != 'manual' AND verified_by_assessment = 0",
                (user_id,),
            )
        else:
            conn.execute("DELETE FROM user_skills WHERE user_id = ? AND verified_by_assessment = 0", (user_id,))
        ts = now_iso()
        for s in skills:
            conn.execute(
                """
                INSERT INTO user_skills (
                    user_id, resume_id, skill_name, category, source, confidence, evidence,
                    proficiency_level, verified_by_assessment, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Resume Extracted', 0, ?)
                ON CONFLICT(user_id, skill_name) DO UPDATE SET
                    resume_id = excluded.resume_id,
                    category = excluded.category,
                    confidence = MAX(user_skills.confidence, excluded.confidence),
                    evidence = COALESCE(NULLIF(excluded.evidence, ''), user_skills.evidence),
                    proficiency_level = CASE
                        WHEN user_skills.verified_by_assessment = 1 THEN user_skills.proficiency_level
                        ELSE 'Resume Extracted'
                    END
                """,
                (
                    user_id,
                    resume_id,
                    s["skill_name"],
                    s.get("category", "Technical"),
                    s.get("source", "nlp"),
                    float(s.get("confidence", 1.0)),
                    s.get("evidence", s.get("matched_phrase", "")),
                    ts,
                ),
            )


def get_user_skills(user_id: int) -> list[dict]:
    """Fetch all current skills for a user."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM user_skills WHERE user_id = ? ORDER BY verified_by_assessment DESC, category ASC, skill_name ASC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def add_user_skill(user_id: int, skill_name: str, category: str = "Technical", source: str = "manual", confidence: float = 1.0, evidence: str = "Manually added by student"):
    """Add or update a single self-reported skill for a user without overwriting assessment verification."""
    with get_connection() as conn:
        prof = "Resume Extracted" if source == "nlp" else "Self-Reported"
        conn.execute(
            """
            INSERT INTO user_skills (
                user_id, resume_id, skill_name, category, source, confidence, evidence,
                proficiency_level, verified_by_assessment, created_at
            )
            VALUES (?, NULL, ?, ?, ?, ?, ?, ?, 0, ?)
            ON CONFLICT(user_id, skill_name) DO UPDATE SET
                category = excluded.category,
                source = CASE WHEN user_skills.verified_by_assessment = 1 THEN user_skills.source ELSE excluded.source END,
                confidence = MAX(user_skills.confidence, excluded.confidence),
                evidence = CASE WHEN user_skills.verified_by_assessment = 1 THEN user_skills.evidence ELSE excluded.evidence END
            """,
            (user_id, skill_name, category, source, confidence, evidence, prof, now_iso()),
        )


def update_skill_from_assessment(
    user_id: int,
    skill_name: str,
    category: str,
    score_percentage: float,
    proficiency_level: str,
    topic_title: str,
    difficulty: str,
):
    """Update or insert a student's skill proficiency based on actual completed assessment results."""
    verified = 1 if score_percentage >= 40.0 else 0
    ev = f"Assessed in '{topic_title}' ({difficulty}): {score_percentage}% ({proficiency_level})"
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id, assessment_score, verified_by_assessment FROM user_skills WHERE user_id = ? AND LOWER(skill_name) = LOWER(?)",
            (user_id, skill_name),
        ).fetchone()
        if existing:
            prev_score = existing["assessment_score"]
            # Keep the higher verified score if student already scored higher previously, or update with latest score
            new_score = max(float(prev_score), float(score_percentage)) if prev_score is not None else float(score_percentage)
            is_ver = 1 if (existing["verified_by_assessment"] == 1 or verified == 1) else 0
            conn.execute(
                """
                UPDATE user_skills
                SET proficiency_level = ?,
                    verified_by_assessment = ?,
                    assessment_score = ?,
                    evidence = ?,
                    confidence = MAX(confidence, ?)
                WHERE id = ?
                """,
                (proficiency_level, is_ver, new_score, ev, round(new_score / 100.0, 2), existing["id"]),
            )
        elif verified:
            # Only add a brand-new skill to user_skills if they demonstrated >= 40% (Intermediate+)
            conn.execute(
                """
                INSERT INTO user_skills (
                    user_id, resume_id, skill_name, category, source, confidence, evidence,
                    proficiency_level, verified_by_assessment, assessment_score, created_at
                )
                VALUES (?, NULL, ?, ?, 'assessment', ?, ?, ?, 1, ?, ?)
                """,
                (
                    user_id,
                    skill_name,
                    category,
                    round(score_percentage / 100.0, 2),
                    ev,
                    proficiency_level,
                    float(score_percentage),
                    now_iso(),
                ),
            )


def remove_user_skill(user_id: int, skill_name: str):
    """Remove a skill from a user's profile."""
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM user_skills WHERE user_id = ? AND LOWER(skill_name) = LOWER(?)",
            (user_id, skill_name),
        )


def get_all_job_roles() -> list[dict]:
    """Return all job roles with their skill counts."""
    with get_connection() as conn:
        roles = conn.execute("SELECT * FROM job_roles ORDER BY id ASC").fetchall()
        result = []
        for role in roles:
            r = dict(role)
            skills = conn.execute(
                "SELECT * FROM role_skills WHERE role_id = ? ORDER BY CASE tier WHEN 'Essential' THEN 1 WHEN 'Intermediate' THEN 2 ELSE 3 END, skill_name ASC",
                (r["id"],),
            ).fetchall()
            r["skills"] = [dict(s) for s in skills]
            r["skill_count"] = len(r["skills"])
            result.append(r)
        return result


def get_job_role_by_id(role_id: int):
    """Return a single job role and its required skills."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM job_roles WHERE id = ?", (role_id,)).fetchone()
        if not row:
            return None
        role = dict(row)
        skills = conn.execute(
            "SELECT * FROM role_skills WHERE role_id = ? ORDER BY CASE tier WHEN 'Essential' THEN 1 WHEN 'Intermediate' THEN 2 ELSE 3 END, skill_name ASC",
            (role_id,),
        ).fetchall()
        role["skills"] = [dict(s) for s in skills]
        return role


def get_courses_for_skill(skill_name: str) -> list[dict]:
    """Return curated courses matching a skill name."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM courses WHERE LOWER(skill_name) = LOWER(?) ORDER BY is_verified_url DESC, id ASC",
            (skill_name,),
        ).fetchall()
        return [dict(r) for r in rows]


def save_analysis(
    user_id: int,
    resume_id: int | None,
    role_id: int,
    analysis_result: dict,
    recommendations: list[dict],
    roadmap: list[dict],
) -> int:
    """Persist a complete skill gap analysis, its course recommendations, and roadmap items."""
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO analyses (
                user_id, resume_id, role_id, total_required, matched_count, partial_count,
                missing_count, coverage_percentage, readiness_level,
                matched_json, partial_json, missing_json, tier_breakdown_json,
                explanation, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                resume_id,
                role_id,
                analysis_result["total_required"],
                analysis_result["matched_count"],
                analysis_result["partial_count"],
                analysis_result["missing_count"],
                analysis_result["coverage_percentage"],
                analysis_result["readiness_level"],
                json.dumps(analysis_result["matched_skills"]),
                json.dumps(analysis_result["partial_skills"]),
                json.dumps(analysis_result["missing_skills"]),
                json.dumps(analysis_result["tier_breakdown"]),
                analysis_result["explanation"],
                now_iso(),
            ),
        )
        analysis_id = cur.lastrowid

        for rec in recommendations:
            conn.execute(
                """
                INSERT INTO analysis_recommendations (analysis_id, skill_name, course_id, priority_level, gap_status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (analysis_id, rec["skill_name"], rec["course_id"], rec["priority_level"], rec["gap_status"]),
            )

        for idx, item in enumerate(roadmap, start=1):
            conn.execute(
                """
                INSERT INTO roadmap_items (
                    analysis_id, stage, skill_name, title, description, deliverable,
                    estimated_hours, sort_order, is_completed, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    item["stage"],
                    item["skill_name"],
                    item["title"],
                    item["description"],
                    item["deliverable"],
                    int(item.get("estimated_hours", 8)),
                    idx,
                    int(item.get("is_completed", 0)),
                    item.get("completed_at"),
                ),
            )

        conn.execute("UPDATE users SET target_role_id = ? WHERE id = ?", (role_id, user_id))
        return analysis_id


def update_analysis_in_place(
    analysis_id: int,
    analysis_result: dict,
    recommendations: list[dict],
    roadmap: list[dict],
) -> int:
    """Dynamically refresh an existing analysis when skills change while preserving completed roadmap tasks."""
    with get_connection() as conn:
        prev_items = conn.execute(
            "SELECT stage, skill_name, is_completed, completed_at FROM roadmap_items WHERE analysis_id = ?",
            (analysis_id,),
        ).fetchall()
        completed_lookup = {
            (row["stage"], row["skill_name"].lower()): (row["is_completed"], row["completed_at"])
            for row in prev_items
            if row["is_completed"]
        }

        conn.execute(
            """
            UPDATE analyses
            SET total_required = ?, matched_count = ?, partial_count = ?, missing_count = ?,
                coverage_percentage = ?, readiness_level = ?,
                matched_json = ?, partial_json = ?, missing_json = ?, tier_breakdown_json = ?,
                explanation = ?, created_at = ?
            WHERE id = ?
            """,
            (
                analysis_result["total_required"],
                analysis_result["matched_count"],
                analysis_result["partial_count"],
                analysis_result["missing_count"],
                analysis_result["coverage_percentage"],
                analysis_result["readiness_level"],
                json.dumps(analysis_result["matched_skills"]),
                json.dumps(analysis_result["partial_skills"]),
                json.dumps(analysis_result["missing_skills"]),
                json.dumps(analysis_result["tier_breakdown"]),
                analysis_result["explanation"],
                now_iso(),
                analysis_id,
            ),
        )

        conn.execute("DELETE FROM analysis_recommendations WHERE analysis_id = ?", (analysis_id,))
        for rec in recommendations:
            conn.execute(
                """
                INSERT INTO analysis_recommendations (analysis_id, skill_name, course_id, priority_level, gap_status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (analysis_id, rec["skill_name"], rec["course_id"], rec["priority_level"], rec["gap_status"]),
            )

        conn.execute("DELETE FROM roadmap_items WHERE analysis_id = ?", (analysis_id,))
        for idx, item in enumerate(roadmap, start=1):
            prev_done, prev_at = completed_lookup.get((item["stage"], item["skill_name"].lower()), (0, None))
            conn.execute(
                """
                INSERT INTO roadmap_items (
                    analysis_id, stage, skill_name, title, description, deliverable,
                    estimated_hours, sort_order, is_completed, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis_id,
                    item["stage"],
                    item["skill_name"],
                    item["title"],
                    item["description"],
                    item["deliverable"],
                    int(item.get("estimated_hours", 8)),
                    idx,
                    int(prev_done),
                    prev_at,
                ),
            )
    return analysis_id


def _hydrate_analysis(row) -> dict:
    """Deserialize JSON columns on an analysis record."""
    a = dict(row)
    a["matched_skills"] = json.loads(a["matched_json"])
    a["partial_skills"] = json.loads(a["partial_json"])
    a["missing_skills"] = json.loads(a["missing_json"])
    a["tier_breakdown"] = json.loads(a["tier_breakdown_json"])
    return a


def get_analysis_by_id(analysis_id: int):
    """Fetch a full analysis with role info, recommendations, and roadmap items."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT a.*, r.title AS role_title, r.slug AS role_slug, r.description AS role_description, r.icon AS role_icon
            FROM analyses a
            JOIN job_roles r ON a.role_id = r.id
            WHERE a.id = ?
            """,
            (analysis_id,),
        ).fetchone()
        if not row:
            return None
        analysis = _hydrate_analysis(row)

        rec_rows = conn.execute(
            """
            SELECT ar.id, ar.skill_name, ar.priority_level, ar.gap_status,
                   c.id AS course_id, c.course_title, c.platform, c.url, c.duration, c.level,
                   c.pricing, c.alternative_platform, c.alternative_url, c.is_verified_url
            FROM analysis_recommendations ar
            JOIN courses c ON ar.course_id = c.id
            WHERE ar.analysis_id = ?
            ORDER BY CASE ar.priority_level WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, ar.id ASC
            """,
            (analysis_id,),
        ).fetchall()
        analysis["recommendations"] = [dict(r) for r in rec_rows]

        rm_rows = conn.execute(
            "SELECT * FROM roadmap_items WHERE analysis_id = ? ORDER BY sort_order ASC, id ASC",
            (analysis_id,),
        ).fetchall()
        analysis["roadmap_items"] = [dict(r) for r in rm_rows]
        return analysis


def get_latest_analysis_for_user(user_id: int):
    """Fetch the most recent analysis for a user."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM analyses WHERE user_id = ? ORDER BY id DESC LIMIT 1",
            (user_id,),
        ).fetchone()
    if not row:
        return None
    return get_analysis_by_id(row["id"])


def get_user_analyses_history(user_id: int, limit: int = 10) -> list[dict]:
    """Fetch recent analyses for a user along with roadmap completion stats."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT a.*, r.title AS role_title, r.icon AS role_icon,
                   (SELECT COUNT(*) FROM roadmap_items rm WHERE rm.analysis_id = a.id) AS total_tasks,
                   (SELECT COUNT(*) FROM roadmap_items rm WHERE rm.analysis_id = a.id AND rm.is_completed = 1) AS completed_tasks
            FROM analyses a
            JOIN job_roles r ON a.role_id = r.id
            WHERE a.user_id = ?
            ORDER BY a.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()
        return [_hydrate_analysis(r) for r in rows]


def toggle_roadmap_item(item_id: int, is_completed: bool) -> dict | None:
    """Update completion state of a roadmap task and return updated progress stats."""
    with get_connection() as conn:
        row = conn.execute("SELECT analysis_id FROM roadmap_items WHERE id = ?", (item_id,)).fetchone()
        if not row:
            return None
        analysis_id = row["analysis_id"]
        conn.execute(
            "UPDATE roadmap_items SET is_completed = ?, completed_at = ? WHERE id = ?",
            (1 if is_completed else 0, now_iso() if is_completed else None, item_id),
        )
        stats = conn.execute(
            """
            SELECT COUNT(*) AS total_tasks,
                   COALESCE(SUM(CASE WHEN is_completed = 1 THEN 1 ELSE 0 END), 0) AS completed_tasks,
                   COALESCE(SUM(estimated_hours), 0) AS total_hours,
                   COALESCE(SUM(CASE WHEN is_completed = 1 THEN estimated_hours ELSE 0 END), 0) AS completed_hours
            FROM roadmap_items
            WHERE analysis_id = ?
            """,
            (analysis_id,),
        ).fetchone()
        total = stats["total_tasks"] or 0
        completed = stats["completed_tasks"] or 0
        pct = round((completed / total) * 100, 1) if total > 0 else 0.0
        return {
            "analysis_id": analysis_id,
            "item_id": item_id,
            "is_completed": bool(is_completed),
            "total_tasks": total,
            "completed_tasks": completed,
            "progress_percentage": pct,
            "total_hours": stats["total_hours"],
            "completed_hours": stats["completed_hours"],
        }


def get_roadmap_progress_summary(analysis_id: int) -> dict:
    """Compute overall and stage-by-stage completion metrics for a given analysis."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM roadmap_items WHERE analysis_id = ? ORDER BY sort_order ASC",
            (analysis_id,),
        ).fetchall()
    items = [dict(r) for r in rows]
    total = len(items)
    completed = sum(1 for i in items if i["is_completed"])
    total_hours = sum(i["estimated_hours"] for i in items)
    completed_hours = sum(i["estimated_hours"] for i in items if i["is_completed"])

    stages = {}
    for stage_name in ("Stage 1: Beginner", "Stage 2: Intermediate", "Stage 3: Advanced"):
        stage_items = [i for i in items if i["stage"] == stage_name]
        st_total = len(stage_items)
        st_done = sum(1 for i in stage_items if i["is_completed"])
        stages[stage_name] = {
            "total": st_total,
            "completed": st_done,
            "percentage": round((st_done / st_total) * 100, 1) if st_total > 0 else 0.0,
            "hours": sum(i["estimated_hours"] for i in stage_items),
            "completed_hours": sum(i["estimated_hours"] for i in stage_items if i["is_completed"]),
        }

    return {
        "total_tasks": total,
        "completed_tasks": completed,
        "progress_percentage": round((completed / total) * 100, 1) if total > 0 else 0.0,
        "total_hours": total_hours,
        "completed_hours": completed_hours,
        "stages": stages,
    }
