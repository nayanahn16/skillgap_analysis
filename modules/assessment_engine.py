"""Backend assessment engine: branch topic mapping, secure quiz attempts, grading, and analytics."""

import json
import random
from datetime import datetime

from modules.database import (
    get_connection,
    now_iso,
    update_skill_from_assessment,
)
from modules.nlp_extractor import normalize_skill_name


def classify_assessment_proficiency(score_percentage: float) -> str:
    """Map assessment score percentage to the 4 official proficiency tiers."""
    if score_percentage < 40.0:
        return "Beginner"
    if score_percentage < 70.0:
        return "Intermediate"
    if score_percentage < 90.0:
        return "Advanced"
    return "Excellent"


def format_duration_seconds(seconds: int) -> str:
    """Format elapsed seconds cleanly as 'Xm Ys'."""
    secs = max(0, int(seconds))
    mins, rem = divmod(secs, 60)
    if mins == 0:
        return f"{rem}s"
    return f"{mins}m {rem:02d}s"


def get_topic_by_id(topic_id: int) -> dict | None:
    """Fetch an assessment topic by id."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM assessment_topics WHERE id = ?", (topic_id,)).fetchone()
        return dict(row) if row else None


def get_topics_for_branch(branch_code: str, user_id: int) -> list[dict]:
    """Return branch-specific assessment topics enriched with the active student's attempt stats."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT at.*,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Beginner') AS beginner_count,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Intermediate') AS intermediate_count,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Advanced') AS advanced_count
            FROM branch_assessment_topics bat
            JOIN assessment_topics at ON bat.topic_id = at.id
            WHERE bat.branch_code = ?
            ORDER BY bat.sort_order ASC, at.id ASC
            """,
            (branch_code,),
        ).fetchall()

        attempts = conn.execute(
            """
            SELECT topic_id, difficulty, score_percentage, proficiency_level, completed_at
            FROM assessment_attempts
            WHERE user_id = ? AND status = 'completed'
            ORDER BY id DESC
            """,
            (user_id,),
        ).fetchall()

    by_topic: dict[int, list[dict]] = {}
    for a in attempts:
        by_topic.setdefault(a["topic_id"], []).append(dict(a))

    topics = []
    for row in rows:
        t = dict(row)
        t_attempts = by_topic.get(t["id"], [])
        t["attempt_count"] = len(t_attempts)
        if t_attempts:
            t["latest_score"] = t_attempts[0]["score_percentage"]
            t["latest_proficiency"] = t_attempts[0]["proficiency_level"]
            t["best_score"] = max(a["score_percentage"] for a in t_attempts)
            t["last_attempted_at"] = t_attempts[0]["completed_at"]
        else:
            t["latest_score"] = None
            t["latest_proficiency"] = "Not Attempted"
            t["best_score"] = None
            t["last_attempted_at"] = None
        topics.append(t)
    return topics


def get_other_topics(branch_code: str, user_id: int) -> list[dict]:
    """Return assessment topics from other branches so students can explore extra technical tests."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT at.*,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Beginner') AS beginner_count,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Intermediate') AS intermediate_count,
                   (SELECT COUNT(*) FROM assessment_questions aq WHERE aq.topic_id = at.id AND aq.difficulty = 'Advanced') AS advanced_count
            FROM assessment_topics at
            WHERE at.id NOT IN (
                SELECT topic_id FROM branch_assessment_topics WHERE branch_code = ?
            )
            ORDER BY at.title ASC
            """,
            (branch_code,),
        ).fetchall()
    return [dict(r) for r in rows]


def start_assessment_attempt(user_id: int, topic_id: int, difficulty: str) -> tuple[int | None, str]:
    """Create a secure in-progress quiz attempt without exposing answers to the client."""
    if difficulty not in ("Beginner", "Intermediate", "Advanced"):
        return None, "Invalid difficulty level selected."

    with get_connection() as conn:
        topic = conn.execute("SELECT * FROM assessment_topics WHERE id = ?", (topic_id,)).fetchone()
        if not topic:
            return None, "Assessment topic not found."

        q_rows = conn.execute(
            """
            SELECT id FROM assessment_questions
            WHERE topic_id = ? AND difficulty = ?
            ORDER BY id ASC
            """,
            (topic_id, difficulty),
        ).fetchall()
        if not q_rows:
            return None, f"No questions available for {topic['title']} ({difficulty})."

        q_ids = [r["id"] for r in q_rows]
        random.shuffle(q_ids)
        # Keep 10-15 questions per quiz
        q_ids = q_ids[:15]

        cur = conn.execute(
            """
            INSERT INTO assessment_attempts (
                user_id, topic_id, difficulty, status, question_ids_json,
                total_questions, started_at
            )
            VALUES (?, ?, ?, 'in_progress', ?, ?, ?)
            """,
            (user_id, topic_id, difficulty, json.dumps(q_ids), len(q_ids), now_iso()),
        )
        return cur.lastrowid, ""


def get_quiz_attempt_for_user(attempt_id: int, user_id: int) -> dict | None:
    """
    Fetch an attempt and its questions WITHOUT correct_option or explanation.
    Enforces strict student ownership (user_id).
    """
    with get_connection() as conn:
        attempt = conn.execute(
            """
            SELECT aa.*, at.title AS topic_title, at.mapped_skill_name, at.description AS topic_description, at.icon AS topic_icon
            FROM assessment_attempts aa
            JOIN assessment_topics at ON aa.topic_id = at.id
            WHERE aa.id = ? AND aa.user_id = ?
            """,
            (attempt_id, user_id),
        ).fetchone()
        if not attempt:
            return None

        attempt_dict = dict(attempt)
        q_ids = json.loads(attempt_dict["question_ids_json"])
        placeholders = ",".join("?" for _ in q_ids)
        q_rows = conn.execute(
            f"""
            SELECT id, topic_id, difficulty, question_text, option_a, option_b, option_c, option_d
            FROM assessment_questions
            WHERE id IN ({placeholders})
            """,
            q_ids,
        ).fetchall()

    q_by_id = {row["id"]: dict(row) for row in q_rows}
    ordered_questions = [q_by_id[qid] for qid in q_ids if qid in q_by_id]
    attempt_dict["questions"] = ordered_questions
    return attempt_dict


def submit_assessment_attempt(
    attempt_id: int,
    user_id: int,
    submitted_answers: dict[str, str],
    client_elapsed_seconds: int | None = None,
) -> tuple[dict | None, bool, str]:
    """
    Validate and grade submitted answers strictly on the backend.
    Prevents duplicate submissions and unauthorized access.
    Returns (result_dict, already_submitted_flag, message).
    """
    with get_connection() as conn:
        attempt = conn.execute(
            """
            SELECT aa.*, at.title AS topic_title, at.mapped_skill_name
            FROM assessment_attempts aa
            JOIN assessment_topics at ON aa.topic_id = at.id
            WHERE aa.id = ? AND aa.user_id = ?
            """,
            (attempt_id, user_id),
        ).fetchone()
        if not attempt:
            return None, False, "Assessment attempt not found or unauthorized."

        if attempt["status"] == "completed":
            return get_attempt_result(attempt_id, user_id), True, "This assessment was already submitted."

        q_ids = json.loads(attempt["question_ids_json"])
        placeholders = ",".join("?" for _ in q_ids)
        q_rows = conn.execute(
            f"""
            SELECT id, question_text, option_a, option_b, option_c, option_d, correct_option, explanation
            FROM assessment_questions
            WHERE id IN ({placeholders})
            """,
            q_ids,
        ).fetchall()
        q_by_id = {r["id"]: dict(r) for r in q_rows}

        correct_count = 0
        incorrect_count = 0
        for qid in q_ids:
            q = q_by_id.get(qid)
            if not q:
                continue
            raw_choice = (submitted_answers.get(str(qid)) or "").strip().upper()
            selected = raw_choice if raw_choice in ("A", "B", "C", "D") else None
            is_correct = 1 if selected == q["correct_option"] else 0
            if is_correct:
                correct_count += 1
            else:
                incorrect_count += 1

            conn.execute(
                """
                INSERT INTO assessment_responses (attempt_id, question_id, selected_option, is_correct)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(attempt_id, question_id) DO UPDATE SET
                    selected_option = excluded.selected_option,
                    is_correct = excluded.is_correct
                """,
                (attempt_id, qid, selected, is_correct),
            )

        total_q = len(q_ids)
        score_pct = round((correct_count / total_q) * 100, 1) if total_q > 0 else 0.0
        proficiency = classify_assessment_proficiency(score_pct)

        completed_ts = now_iso()
        try:
            started_dt = datetime.strptime(attempt["started_at"], "%Y-%m-%d %H:%M:%S")
            completed_dt = datetime.strptime(completed_ts, "%Y-%m-%d %H:%M:%S")
            server_elapsed = max(1, int((completed_dt - started_dt).total_seconds()))
        except Exception:
            server_elapsed = 1

        if client_elapsed_seconds is not None and 0 < int(client_elapsed_seconds) <= server_elapsed + 5:
            elapsed = int(client_elapsed_seconds)
        else:
            elapsed = server_elapsed

        conn.execute(
            """
            UPDATE assessment_attempts
            SET status = 'completed',
                correct_count = ?,
                incorrect_count = ?,
                score_percentage = ?,
                proficiency_level = ?,
                time_taken_seconds = ?,
                completed_at = ?
            WHERE id = ?
            """,
            (correct_count, incorrect_count, score_pct, proficiency, elapsed, completed_ts, attempt_id),
        )

    # Update verified skill proficiency in user_skills based on actual completed result
    canonical_skill, skill_cat = normalize_skill_name(attempt["mapped_skill_name"])
    update_skill_from_assessment(
        user_id=user_id,
        skill_name=canonical_skill,
        category=skill_cat,
        score_percentage=score_pct,
        proficiency_level=proficiency,
        topic_title=attempt["topic_title"],
        difficulty=attempt["difficulty"],
    )

    return get_attempt_result(attempt_id, user_id), False, "Assessment graded and saved."


def get_attempt_result(attempt_id: int, user_id: int) -> dict | None:
    """
    Fetch full graded assessment breakdown for the owning student ONLY.
    Includes question-level review, explanations, and attempt-over-attempt improvement.
    """
    with get_connection() as conn:
        attempt = conn.execute(
            """
            SELECT aa.*, at.title AS topic_title, at.mapped_skill_name, at.description AS topic_description, at.icon AS topic_icon
            FROM assessment_attempts aa
            JOIN assessment_topics at ON aa.topic_id = at.id
            WHERE aa.id = ? AND aa.user_id = ?
            """,
            (attempt_id, user_id),
        ).fetchone()
        if not attempt:
            return None

        a = dict(attempt)
        a["time_taken_formatted"] = format_duration_seconds(a["time_taken_seconds"])

        q_ids = json.loads(a["question_ids_json"])
        placeholders = ",".join("?" for _ in q_ids)
        rows = conn.execute(
            f"""
            SELECT q.id, q.question_text, q.option_a, q.option_b, q.option_c, q.option_d,
                   q.correct_option, q.explanation,
                   r.selected_option, r.is_correct
            FROM assessment_questions q
            LEFT JOIN assessment_responses r ON r.question_id = q.id AND r.attempt_id = ?
            WHERE q.id IN ({placeholders})
            """,
            [attempt_id] + q_ids,
        ).fetchall()
        row_by_id = {r["id"]: dict(r) for r in rows}

        # Check prior completed attempt on same topic for improvement calculation
        prev_row = conn.execute(
            """
            SELECT score_percentage, difficulty, completed_at
            FROM assessment_attempts
            WHERE user_id = ? AND topic_id = ? AND status = 'completed' AND id < ?
            ORDER BY id DESC LIMIT 1
            """,
            (user_id, a["topic_id"], attempt_id),
        ).fetchone()

    review_items = []
    for idx, qid in enumerate(q_ids, start=1):
        item = row_by_id.get(qid)
        if not item:
            continue
        opt_map = {
            "A": item["option_a"],
            "B": item["option_b"],
            "C": item["option_c"],
            "D": item["option_d"],
        }
        item["number"] = idx
        item["selected_text"] = opt_map.get(item["selected_option"], "Not Answered")
        item["correct_text"] = opt_map.get(item["correct_option"], "")
        review_items.append(item)

    a["review_items"] = review_items
    if prev_row:
        a["previous_score"] = prev_row["score_percentage"]
        a["improvement_delta"] = round(a["score_percentage"] - prev_row["score_percentage"], 1)
    else:
        a["previous_score"] = None
        a["improvement_delta"] = None

    return a


def get_user_assessment_history(user_id: int, limit: int = 30) -> list[dict]:
    """Fetch completed assessment history strictly scoped to user_id."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT aa.*, at.title AS topic_title, at.mapped_skill_name, at.icon AS topic_icon
            FROM assessment_attempts aa
            JOIN assessment_topics at ON aa.topic_id = at.id
            WHERE aa.user_id = ? AND aa.status = 'completed'
            ORDER BY aa.id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ).fetchall()

    history = []
    # Compute attempt-to-attempt improvement per topic chronologically
    seen_topic_prev: dict[int, float] = {}
    chronological = [dict(r) for r in reversed(rows)]
    for item in chronological:
        item["time_taken_formatted"] = format_duration_seconds(item["time_taken_seconds"])
        tid = item["topic_id"]
        if tid in seen_topic_prev:
            item["improvement_delta"] = round(item["score_percentage"] - seen_topic_prev[tid], 1)
        else:
            item["improvement_delta"] = None
        seen_topic_prev[tid] = item["score_percentage"]
        history.append(item)

    history.reverse()
    return history


def get_user_assessment_analytics(user_id: int) -> dict:
    """Compute topic-wise performance, strongest/weakest topics, and improvement metrics from real attempts."""
    history = get_user_assessment_history(user_id, limit=100)
    if not history:
        return {
            "total_attempts": 0,
            "topics_assessed": 0,
            "average_score": 0.0,
            "best_score": 0.0,
            "strongest_topics": [],
            "weakest_topics": [],
            "topics_to_improve": [],
            "topic_summaries": [],
            "chart_labels": [],
            "chart_scores": [],
        }

    by_topic: dict[int, list[dict]] = {}
    for item in history:
        by_topic.setdefault(item["topic_id"], []).append(item)

    topic_summaries = []
    for tid, items in by_topic.items():
        # items are newest-first
        latest = items[0]
        first = items[-1]
        avg_score = round(sum(i["score_percentage"] for i in items) / len(items), 1)
        best_score = max(i["score_percentage"] for i in items)
        delta = round(latest["score_percentage"] - first["score_percentage"], 1) if len(items) > 1 else None
        topic_summaries.append(
            {
                "topic_id": tid,
                "topic_title": latest["topic_title"],
                "mapped_skill_name": latest["mapped_skill_name"],
                "attempts": len(items),
                "latest_score": latest["score_percentage"],
                "latest_proficiency": latest["proficiency_level"],
                "latest_difficulty": latest.get("difficulty", "Technical"),
                "best_score": best_score,
                "avg_score": avg_score,
                "improvement": delta,
                "latest_attempt_id": latest["id"],
            }
        )

    topic_summaries.sort(key=lambda x: (-x["latest_score"], x["topic_title"]))
    strongest = [t for t in topic_summaries if t["latest_score"] >= 70.0]
    if not strongest and topic_summaries:
        strongest = topic_summaries[:2]

    weakest = sorted([t for t in topic_summaries if t["latest_score"] < 70.0], key=lambda x: x["latest_score"])
    topics_to_improve = [t for t in topic_summaries if t["latest_score"] < 70.0]

    overall_avg = round(sum(i["score_percentage"] for i in history) / len(history), 1)
    overall_best = max(i["score_percentage"] for i in history)

    return {
        "total_attempts": len(history),
        "topics_assessed": len(topic_summaries),
        "average_score": overall_avg,
        "best_score": overall_best,
        "strongest_topics": strongest[:3],
        "weakest_topics": weakest[:3],
        "topics_to_improve": topics_to_improve,
        "topic_summaries": topic_summaries,
        "chart_labels": [t["topic_title"] for t in topic_summaries],
        "chart_scores": [t["latest_score"] for t in topic_summaries],
    }
