"""Main Flask application for the AI-Powered Skill Gap Analysis Platform."""

import os
import threading
import uuid
import webbrowser
from collections import defaultdict

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.utils import secure_filename

from modules.assessment_engine import (
    get_attempt_result,
    get_other_topics,
    get_quiz_attempt_for_user,
    get_topics_for_branch,
    get_user_assessment_analytics,
    get_user_assessment_history,
    start_assessment_attempt,
    submit_assessment_attempt,
)
from modules.branch_data import CAREER_INTEREST_OPTIONS
from modules.phase3_engine import (
    VALID_DIFFICULTIES,
    VALID_PROJECT_STATUSES,
    add_custom_project_for_student,
    delete_student_project,
    get_learning_resources,
    get_project_by_id_or_slug,
    get_student_learning_roadmap,
    get_student_projects_with_stats,
    recommend_projects_for_student,
    save_project_for_student,
    sync_student_learning_roadmap,
    toggle_student_learning_topic,
    update_student_project,
)
from modules.hr_demo_data import (
    DEMO_HR_CANDIDATES,
    DEMO_HR_EMAIL,
    DEMO_HR_PASSWORD,
    get_hr_candidates_with_status,
    get_hr_demo_jobs,
    get_hr_shortlisted_ids,
)
from modules.database import (
    add_user_skill,
    calculate_profile_completion,
    create_user,
    get_all_branch_career_paths_map,
    get_all_branch_skills_map,
    get_all_branches,
    get_all_job_roles,
    get_all_users,
    get_analysis_by_id,
    get_branch_skills,
    get_career_paths_for_branch,
    get_job_role_by_id,
    get_latest_analysis_for_user,
    get_latest_resume,
    get_roadmap_progress_summary,
    get_user_analyses_history,
    get_user_by_id,
    get_user_resumes,
    get_user_skills,
    init_db,
    remove_user_skill,
    replace_user_skills_from_resume,
    resolve_branch,
    save_analysis,
    save_resume,
    toggle_roadmap_item,
    update_analysis_in_place,
    update_student_profile,
)
from modules.nlp_extractor import (
    extract_skills_from_text,
    get_all_known_skills,
    normalize_skill_name,
)
from modules.recommender import build_course_recommendations, build_learning_roadmap
from modules.resume_parser import extract_resume_text
from modules.seed_data import SAMPLE_RESUMES, seed_database
from modules.skill_matcher import analyze_skill_gap

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "skill-gap-ai-dev-secret-2026")
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB max upload

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_active_user() -> dict:
    """Resolve the active student profile from Flask session or default to the first seeded profile."""
    user_id = session.get("user_id")
    user = get_user_by_id(user_id) if user_id else get_user_by_id(1)
    if user:
        session["user_id"] = user["id"]
    return user


def resolve_analysis_for_request(user_id: int, analysis_id: int | None = None):
    """Fetch requested analysis only if owned by active student, otherwise fall back to latest."""
    if analysis_id:
        analysis = get_analysis_by_id(analysis_id)
        if analysis and analysis["user_id"] == user_id:
            return analysis
    return get_latest_analysis_for_user(user_id)


def group_skills_by_category(skills: list[dict]) -> dict[str, list[dict]]:
    grouped = defaultdict(list)
    for skill in skills:
        grouped[skill.get("category", "Technical")].append(skill)
    return dict(sorted(grouped.items(), key=lambda kv: kv[0]))


@app.context_processor
def inject_global_context():
    """Make active user, all profiles, branches, and job roles available to base navigation."""
    try:
        active_user = get_active_user()
        all_users = get_all_users()
        all_roles = get_all_job_roles()
        all_branches = get_all_branches()
    except Exception:
        active_user, all_users, all_roles, all_branches = None, [], [], []
    return {
        "active_user": active_user,
        "all_users": all_users,
        "nav_roles": all_roles,
        "nav_branches": all_branches,
    }


# ---------------------------------------------------------------------------
# Page Routes (8 Core Pages)
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """1. Home / Landing Page."""
    roles = get_all_job_roles()
    return render_template("index.html", roles=roles)


@app.route("/dashboard")
def dashboard():
    """2. Personalized User Dashboard."""
    user = get_active_user()
    skills = get_user_skills(user["id"])
    user_skill_names = {s["skill_name"].lower() for s in skills}
    latest_analysis = get_latest_analysis_for_user(user["id"])
    history = get_user_analyses_history(user["id"], limit=6)
    latest_resume = get_latest_resume(user["id"])
    roles = get_all_job_roles()
    progress = get_roadmap_progress_summary(latest_analysis["id"]) if latest_analysis else None

    active_branch = resolve_branch(user.get("branch"))
    branch_code = active_branch["code"] if active_branch else "CSE"
    branch_paths = get_career_paths_for_branch(branch_code)
    branch_skills_data = get_branch_skills(branch_code)
    profile_completion = calculate_profile_completion(user, skills)

    target_role = None
    if user.get("target_role_id"):
        target_role = get_job_role_by_id(user["target_role_id"])
    elif latest_analysis:
        target_role = get_job_role_by_id(latest_analysis["role_id"])

    career_interests = [c.strip() for c in (user.get("career_interests") or "").split(",") if c.strip()]
    recommended_career_path = (
        user.get("preferred_career_path")
        or (target_role["title"] if target_role else None)
        or (branch_paths[0]["career_title"] if branch_paths else "Software Developer")
    )

    # Curated skills to learn derived strictly from missing/partial role gaps + missing branch skills
    recommended_skills = []
    seen_rec = set()
    if latest_analysis:
        for sk in latest_analysis.get("missing_skills", []):
            if sk["skill_name"].lower() not in seen_rec:
                seen_rec.add(sk["skill_name"].lower())
                recommended_skills.append({"skill_name": sk["skill_name"], "source": f"{sk['tier']} Role Gap"})
        for sk in latest_analysis.get("partial_skills", []):
            if sk["skill_name"].lower() not in seen_rec:
                seen_rec.add(sk["skill_name"].lower())
                recommended_skills.append({"skill_name": sk["skill_name"], "source": "Partial Match Upgrade"})

    for bsk in branch_skills_data["flat"]:
        if bsk["skill_name"].lower() not in user_skill_names and bsk["skill_name"].lower() not in seen_rec:
            seen_rec.add(bsk["skill_name"].lower())
            recommended_skills.append({"skill_name": bsk["skill_name"], "source": f"{active_branch['short_label']} • {bsk['skill_category']}"})

    assessment_analytics = get_user_assessment_analytics(user["id"])
    verified_skills_count = sum(1 for s in skills if s.get("verified_by_assessment"))
    phase3_projects = recommend_projects_for_student(user)
    my_projects_data = get_student_projects_with_stats(user["id"])
    my_roadmap_summary = get_student_learning_roadmap(user["id"])

    return render_template(
        "dashboard.html",
        user=user,
        skills=skills,
        user_skill_names=user_skill_names,
        grouped_skills=group_skills_by_category(skills),
        analysis=latest_analysis,
        history=history,
        latest_resume=latest_resume,
        roles=roles,
        progress=progress,
        active_branch=active_branch,
        branch_paths=branch_paths,
        branch_skills_grouped=branch_skills_data["grouped"],
        profile_completion=profile_completion,
        target_role=target_role,
        career_interests=career_interests,
        recommended_career_path=recommended_career_path,
        recommended_skills=recommended_skills[:10],
        assessment_analytics=assessment_analytics,
        verified_skills_count=verified_skills_count,
        top_projects=phase3_projects["top_recommended"][:3],
        my_projects_stats=my_projects_data["stats"],
        my_roadmap_summary=my_roadmap_summary,
    )


@app.route("/upload", methods=["GET", "POST"])
def upload_resume():
    """3. Resume Upload & NLP Skill Extraction Page."""
    user = get_active_user()
    roles = get_all_job_roles()

    if request.method == "POST":
        action_mode = request.form.get("mode", "file")
        raw_text = ""
        saved_filename = ""
        original_filename = ""
        file_type = "TXT"

        if action_mode == "paste":
            raw_text = (request.form.get("resume_text") or "").strip()
            if not raw_text:
                flash("Please paste your resume text before extracting skills.", "warning")
                return redirect(url_for("upload_resume"))
            original_filename = "pasted_resume_text.txt"
            saved_filename = f"{uuid.uuid4().hex}_pasted.txt"
            with open(os.path.join(app.config["UPLOAD_FOLDER"], saved_filename), "w", encoding="utf-8") as f:
                f.write(raw_text)
        elif action_mode == "sample":
            sample_idx = int(request.form.get("sample_index", 0))
            sample = SAMPLE_RESUMES[sample_idx % len(SAMPLE_RESUMES)]
            raw_text = sample["resume_text"]
            original_filename = sample["resume_filename"]
            saved_filename = sample["resume_filename"]
            file_type = "SAMPLE"
        else:
            file = request.files.get("resume_file")
            if not file or file.filename == "":
                flash("Please select a PDF or DOCX resume file to upload.", "warning")
                return redirect(url_for("upload_resume"))
            if not allowed_file(file.filename):
                flash("Unsupported format. Please upload a .pdf or .docx file.", "danger")
                return redirect(url_for("upload_resume"))

            original_filename = secure_filename(file.filename)
            ext = original_filename.rsplit(".", 1)[1].lower()
            saved_filename = f"{uuid.uuid4().hex}_{original_filename}"
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], saved_filename)
            file.save(save_path)

            try:
                raw_text, file_type = extract_resume_text(save_path)
            except Exception as exc:
                flash(f"Could not extract text from resume: {exc}", "danger")
                return redirect(url_for("upload_resume"))

            if not raw_text.strip():
                flash("No selectable text was found in the uploaded file. Try a text-based PDF/DOCX or paste text.", "warning")
                return redirect(url_for("upload_resume"))

        resume_id = save_resume(user["id"], saved_filename, original_filename, file_type, raw_text)
        extracted = extract_skills_from_text(raw_text)
        preserve_manual = request.form.get("preserve_manual") == "on"
        replace_user_skills_from_resume(user["id"], resume_id, extracted, preserve_manual=preserve_manual)

        flash(
            f"Extracted {len(extracted)} skills from '{original_filename}' using spaCy & NLTK NLP!",
            "success",
        )

        # Optional immediate analysis if user selected a target role on upload
        quick_role_id = request.form.get("quick_role_id")
        if quick_role_id and quick_role_id.isdigit():
            return _run_and_redirect_analysis(user["id"], int(quick_role_id), resume_id)

        # Dynamically refresh latest active analysis if one already exists
        sync_latest_analysis_for_user(user["id"])
        return redirect(url_for("upload_resume"))

    skills = get_user_skills(user["id"])
    latest_resume = get_latest_resume(user["id"])
    resume_history = get_user_resumes(user["id"])
    known_skills = get_all_known_skills()
    sample_files = [
        f for f in sorted(os.listdir(app.config["UPLOAD_FOLDER"]))
        if f.startswith("sample_") and f.endswith((".pdf", ".docx"))
    ]

    return render_template(
        "upload.html",
        user=user,
        skills=skills,
        grouped_skills=group_skills_by_category(skills),
        latest_resume=latest_resume,
        resume_history=resume_history,
        known_skills=known_skills,
        roles=roles,
        samples=SAMPLE_RESUMES,
        sample_files=sample_files,
    )


@app.route("/roles")
def select_roles():
    """4. Target Job Role Selection Page."""
    user = get_active_user()
    roles = get_all_job_roles()
    skills = get_user_skills(user["id"])
    user_skill_names = {s["skill_name"].lower() for s in skills}
    selected_role_id = request.args.get("role_id", type=int) or user.get("target_role_id") or (roles[0]["id"] if roles else None)
    active_branch = resolve_branch(user.get("branch"))
    branch_paths = get_career_paths_for_branch(active_branch["code"]) if active_branch else []
    branch_role_ids = {p["role_id"] for p in branch_paths if p.get("role_id")}

    # Put branch-recommended roles first so students immediately see relevant career paths while exploring all roles
    ordered_roles = sorted(roles, key=lambda r: (0 if r["id"] in branch_role_ids else 1, r["id"]))

    return render_template(
        "roles.html",
        user=user,
        roles=ordered_roles,
        skills=skills,
        user_skill_names=user_skill_names,
        selected_role_id=selected_role_id,
        active_branch=active_branch,
        branch_role_ids=branch_role_ids,
    )


def sync_latest_analysis_for_user(user_id: int) -> dict | None:
    """Dynamically refresh the user's latest analysis and personalized Phase 3 roadmap when skills/assessments change."""
    sync_student_learning_roadmap(user_id)
    latest = get_latest_analysis_for_user(user_id)
    if not latest:
        return None
    role = get_job_role_by_id(latest["role_id"])
    user_skills = get_user_skills(user_id)
    if not role:
        return None
    result = analyze_skill_gap(user_skills, role)
    recs = build_course_recommendations(result)
    roadmap = build_learning_roadmap(result, role)
    update_analysis_in_place(latest["id"], result, recs, roadmap)
    sync_student_learning_roadmap(user_id)
    return result


def _run_and_redirect_analysis(user_id: int, role_id: int, resume_id: int | None = None):
    """Execute skill gap analysis, generate recommendations & roadmap, persist to SQLite, and redirect."""
    role = get_job_role_by_id(role_id)
    if not role:
        flash("Selected job role was not found.", "danger")
        return redirect(url_for("select_roles"))

    user_skills = get_user_skills(user_id)
    if not user_skills:
        flash("Please upload a resume or add at least one skill before running an analysis.", "warning")
        return redirect(url_for("upload_resume"))

    if resume_id is None:
        latest_res = get_latest_resume(user_id)
        resume_id = latest_res["id"] if latest_res else None

    result = analyze_skill_gap(user_skills, role)
    recs = build_course_recommendations(result)
    roadmap = build_learning_roadmap(result, role)
    analysis_id = save_analysis(user_id, resume_id, role_id, result, recs, roadmap)

    flash(f"Skill Gap Analysis completed for {role['title']} ({result['coverage_percentage']}% coverage).", "success")
    return redirect(url_for("analysis_results", analysis_id=analysis_id))


@app.route("/analyze", methods=["POST"])
def run_analysis():
    """Trigger a new skill gap analysis for the active user and chosen job role."""
    user = get_active_user()
    role_id = request.form.get("role_id", type=int)
    if not role_id:
        flash("Please choose a target job role.", "warning")
        return redirect(url_for("select_roles"))
    return _run_and_redirect_analysis(user["id"], role_id)


@app.route("/analysis")
@app.route("/analysis/<int:analysis_id>")
def analysis_results(analysis_id: int | None = None):
    """5. Skill Gap Analysis Results Page."""
    user = get_active_user()
    analysis = resolve_analysis_for_request(user["id"], analysis_id)
    history = get_user_analyses_history(user["id"], limit=10)
    roles = get_all_job_roles()
    user_skills = get_user_skills(user["id"])

    return render_template(
        "analysis.html",
        user=user,
        analysis=analysis,
        history=history,
        roles=roles,
        user_skills=user_skills,
    )


@app.route("/recommendations")
@app.route("/recommendations/<int:analysis_id>")
def course_recommendations(analysis_id: int | None = None):
    """6. Course Recommendation Page."""
    user = get_active_user()
    analysis = resolve_analysis_for_request(user["id"], analysis_id)
    history = get_user_analyses_history(user["id"], limit=10)

    platforms = []
    if analysis and analysis.get("recommendations"):
        platforms = sorted({r["platform"] for r in analysis["recommendations"]})

    return render_template(
        "recommendations.html",
        user=user,
        analysis=analysis,
        history=history,
        platforms=platforms,
    )


@app.route("/roadmap")
@app.route("/roadmap/<int:analysis_id>")
def learning_roadmap(analysis_id: int | None = None):
    """7. Learning Roadmap Page."""
    user = get_active_user()
    analysis = resolve_analysis_for_request(user["id"], analysis_id)
    history = get_user_analyses_history(user["id"], limit=10)
    progress = get_roadmap_progress_summary(analysis["id"]) if analysis else None

    stages = []
    if analysis:
        stage_order = [
            ("Stage 1: Beginner", "Basic concepts, fundamentals, and introduction to missing Essential skills"),
            ("Stage 2: Intermediate", "Practical implementation, hands-on exercises, and mini-projects"),
            ("Stage 3: Advanced", "Real-world projects, advanced concepts, and technical interview preparation"),
        ]
        for st_name, st_subtitle in stage_order:
            items = [item for item in analysis["roadmap_items"] if item["stage"] == st_name]
            stages.append({"name": st_name, "subtitle": st_subtitle, "items": items})

    return render_template(
        "roadmap.html",
        user=user,
        analysis=analysis,
        stages=stages,
        progress=progress,
        history=history,
    )


@app.route("/progress")
def progress_tracking():
    """8. Progress Tracking & Job Readiness Dashboard Page."""
    user = get_active_user()
    analysis_id = request.args.get("analysis_id", type=int)
    analysis = resolve_analysis_for_request(user["id"], analysis_id)
    history = get_user_analyses_history(user["id"], limit=12)
    progress = get_roadmap_progress_summary(analysis["id"]) if analysis else None
    skills = get_user_skills(user["id"])
    my_projects_stats = get_student_projects_with_stats(user["id"])["stats"]
    my_roadmap_summary = get_student_learning_roadmap(user["id"])

    return render_template(
        "progress.html",
        user=user,
        analysis=analysis,
        history=history,
        progress=progress,
        skills=skills,
        my_projects_stats=my_projects_stats,
        my_roadmap_summary=my_roadmap_summary,
    )


# ---------------------------------------------------------------------------
# Phase 3: Project Recommendations, Personalised Roadmap, Resources & Tracker
# ---------------------------------------------------------------------------

@app.route("/projects")
def projects_catalog():
    """Smart Engineering Project Recommendation System across all 9 branches."""
    user = get_active_user()
    active_branch = resolve_branch(user.get("branch"))
    branch_filter = request.args.get("branch", "ALL")
    difficulty_filter = request.args.get("difficulty", "ALL")
    search_query = (request.args.get("q") or "").strip()

    rec_data = recommend_projects_for_student(
        user,
        branch_filter=None if branch_filter == "ALL" else branch_filter,
        difficulty_filter=None if difficulty_filter == "ALL" else difficulty_filter,
        search_query=search_query,
    )
    branches = get_all_branches()
    my_stats = get_student_projects_with_stats(user["id"])["stats"]

    return render_template(
        "projects.html",
        user=user,
        active_branch=active_branch,
        branches=branches,
        branch_filter=branch_filter,
        difficulty_filter=difficulty_filter,
        search_query=search_query,
        valid_difficulties=VALID_DIFFICULTIES,
        top_recommended=rec_data["top_recommended"],
        projects=rec_data["projects"],
        total_catalog_count=rec_data["total_catalog_count"],
        rec_context=rec_data["context"],
        my_stats=my_stats,
    )


@app.route("/projects/<identifier>")
def project_detail(identifier: str):
    """Project Details page with skills matched, implementation steps, and related resources."""
    user = get_active_user()
    project = get_project_by_id_or_slug(identifier, user)
    if not project:
        flash("Project not found in the recommendation catalog.", "warning")
        return redirect(url_for("projects_catalog"))

    return render_template(
        "project_detail.html",
        user=user,
        project=project,
        ctx=project["context"],
    )


@app.route("/my-projects")
def my_projects():
    """My Projects Tracker: saved recommendations & custom projects isolated per student."""
    user = get_active_user()
    active_branch = resolve_branch(user.get("branch"))
    tracker = get_student_projects_with_stats(user["id"])
    branches = get_all_branches()
    return render_template(
        "my_projects.html",
        user=user,
        active_branch=active_branch,
        projects=tracker["projects"],
        stats=tracker["stats"],
        branches=branches,
        valid_statuses=VALID_PROJECT_STATUSES,
        valid_difficulties=VALID_DIFFICULTIES,
    )


@app.route("/my-projects/save", methods=["POST"])
def save_my_project():
    """Save a recommended catalog project to the active student's My Projects list."""
    user = get_active_user()
    catalog_id = request.form.get("catalog_project_id", type=int)
    if not catalog_id:
        flash("Invalid project selection.", "warning")
        return redirect(request.referrer or url_for("projects_catalog"))

    ok, msg, _ = save_project_for_student(user["id"], catalog_id)
    flash(msg, "success" if ok else "danger")
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(request.referrer or url_for("my_projects"))


@app.route("/my-projects/add", methods=["POST"])
def add_custom_my_project():
    """Add a custom student project to My Projects."""
    user = get_active_user()
    ok, msg, _ = add_custom_project_for_student(
        user_id=user["id"],
        title=request.form.get("title", ""),
        branch_code=request.form.get("branch_code", "CSE"),
        difficulty=request.form.get("difficulty", "Intermediate"),
        description=request.form.get("description", ""),
        technologies_used=request.form.get("technologies_used", ""),
        status=request.form.get("status", "Not Started"),
        github_url=request.form.get("github_url", ""),
        notes=request.form.get("notes", ""),
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("my_projects"))


@app.route("/my-projects/<int:project_id>/update", methods=["POST"])
def update_my_project(project_id: int):
    """Update status, GitHub link, technologies, or notes for an owned project."""
    user = get_active_user()
    ok, msg = update_student_project(
        project_id=project_id,
        user_id=user["id"],
        status=request.form.get("status", "Not Started"),
        notes=request.form.get("notes", ""),
        github_url=request.form.get("github_url", ""),
        technologies_used=request.form.get("technologies_used", ""),
    )
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("my_projects"))


@app.route("/my-projects/<int:project_id>/delete", methods=["POST"])
def delete_my_project(project_id: int):
    """Remove an owned project from My Projects."""
    user = get_active_user()
    deleted = delete_student_project(project_id, user["id"])
    flash(
        "Project removed from your tracker." if deleted else "Project not found in your account.",
        "info" if deleted else "danger",
    )
    return redirect(url_for("my_projects"))


@app.route("/my-roadmap")
def my_learning_roadmap():
    """Personalised Learning Roadmap driven by Profile, Skill Gaps, and Phase 2 Assessment Scores."""
    user = get_active_user()
    roadmap = get_student_learning_roadmap(user["id"])
    return render_template(
        "my_roadmap.html",
        user=user,
        roadmap=roadmap,
        ctx=roadmap.get("context", {}),
    )


@app.route("/api/my-roadmap/<int:topic_id>/toggle", methods=["POST"])
def api_toggle_my_roadmap(topic_id: int):
    """Toggle completion status on a student's personalized learning roadmap topic."""
    user = get_active_user()
    payload = request.get_json(silent=True) or {}
    is_completed = bool(payload.get("is_completed", False))
    updated = toggle_student_learning_topic(topic_id, user["id"], is_completed)
    if not updated:
        return jsonify({"ok": False, "error": "Learning topic not found for active student."}), 404
    return jsonify({"ok": True, **updated})


@app.route("/resources")
def learning_resources_page():
    """Curated Engineering Learning Resources library with branch, topic, difficulty, and type filters."""
    user = get_active_user()
    active_branch = resolve_branch(user.get("branch"))
    branch_filter = request.args.get("branch", "ALL")
    topic_filter = request.args.get("topic", "ALL")
    difficulty_filter = request.args.get("difficulty", "ALL")
    type_filter = request.args.get("type", "ALL")
    search_query = (request.args.get("q") or "").strip()

    res_data = get_learning_resources(
        branch_code=None if branch_filter == "ALL" else branch_filter,
        topic=None if topic_filter == "ALL" else topic_filter,
        difficulty=None if difficulty_filter == "ALL" else difficulty_filter,
        resource_type=None if type_filter == "ALL" else type_filter,
        search_query=search_query,
    )
    branches = get_all_branches()
    return render_template(
        "resources.html",
        user=user,
        active_branch=active_branch,
        branches=branches,
        branch_filter=branch_filter,
        topic_filter=topic_filter,
        difficulty_filter=difficulty_filter,
        type_filter=type_filter,
        search_query=search_query,
        res_data=res_data,
    )


# ---------------------------------------------------------------------------
# Skill Management, Profile & Roadmap Interactive Endpoints
# ---------------------------------------------------------------------------

@app.route("/skills/add", methods=["POST"])
def add_skill_form():
    """Form endpoint to add a skill manually, refresh active analysis, and redirect back."""
    user = get_active_user()
    raw_skill = (request.form.get("skill_name") or "").strip()
    if raw_skill:
        canonical, category = normalize_skill_name(raw_skill)
        add_user_skill(user["id"], canonical, category=category, source="manual", confidence=1.0)
        synced = sync_latest_analysis_for_user(user["id"])
        if synced:
            flash(
                f"Added '{canonical}' ({category}). Updated {synced['role_title']} readiness to {synced['coverage_percentage']}%.",
                "success",
            )
        else:
            flash(f"Added skill '{canonical}' ({category}).", "success")
    return redirect(request.referrer or url_for("upload_resume"))


@app.route("/skills/edit", methods=["POST"])
def edit_skill_form():
    """Form endpoint to rename/edit an extracted or manual skill and refresh active analysis."""
    user = get_active_user()
    old_skill = (request.form.get("old_skill_name") or "").strip()
    new_skill = (request.form.get("new_skill_name") or "").strip()
    if old_skill and new_skill:
        remove_user_skill(user["id"], old_skill)
        canonical, category = normalize_skill_name(new_skill)
        add_user_skill(user["id"], canonical, category=category, source="manual", confidence=1.0, evidence=f"Edited from '{old_skill}'")
        synced = sync_latest_analysis_for_user(user["id"])
        if synced:
            flash(
                f"Updated '{old_skill}' → '{canonical}'. {synced['role_title']} coverage is now {synced['coverage_percentage']}%.",
                "success",
            )
        else:
            flash(f"Updated '{old_skill}' → '{canonical}'.", "success")
    return redirect(request.referrer or url_for("upload_resume"))


@app.route("/skills/remove", methods=["POST"])
def remove_skill_form():
    """Form endpoint to remove a skill, refresh active analysis, and redirect back."""
    user = get_active_user()
    skill_name = (request.form.get("skill_name") or "").strip()
    if skill_name:
        remove_user_skill(user["id"], skill_name)
        synced = sync_latest_analysis_for_user(user["id"])
        if synced:
            flash(
                f"Removed '{skill_name}'. Updated {synced['role_title']} coverage to {synced['coverage_percentage']}%.",
                "info",
            )
        else:
            flash(f"Removed skill '{skill_name}'.", "info")
    return redirect(request.referrer or url_for("upload_resume"))


@app.route("/api/skills/add", methods=["POST"])
def api_add_skill():
    """JSON API to manually add a skill and refresh active analysis."""
    user = get_active_user()
    data = request.get_json(silent=True) or {}
    raw_skill = (data.get("skill_name") or "").strip()
    if not raw_skill:
        return jsonify({"error": "Skill name is required."}), 400
    canonical, category = normalize_skill_name(raw_skill)
    add_user_skill(user["id"], canonical, category=category, source="manual", confidence=1.0)
    synced = sync_latest_analysis_for_user(user["id"])
    return jsonify({"skill_name": canonical, "category": category, "source": "manual", "synced_analysis": synced})


@app.route("/api/skills/remove", methods=["POST"])
def api_remove_skill():
    """JSON API to remove a skill and refresh active analysis."""
    user = get_active_user()
    data = request.get_json(silent=True) or {}
    skill_name = (data.get("skill_name") or "").strip()
    if not skill_name:
        return jsonify({"error": "Skill name is required."}), 400
    remove_user_skill(user["id"], skill_name)
    synced = sync_latest_analysis_for_user(user["id"])
    return jsonify({"removed": skill_name, "synced_analysis": synced})


@app.route("/api/roadmap/<int:item_id>/toggle", methods=["POST"])
def api_toggle_roadmap_item(item_id: int):
    """Toggle a roadmap checklist item and return updated completion metrics."""
    data = request.get_json(silent=True) or {}
    is_completed = bool(data.get("is_completed", False))
    updated = toggle_roadmap_item(item_id, is_completed)
    if not updated:
        return jsonify({"error": "Roadmap item not found."}), 404
    summary = get_roadmap_progress_summary(updated["analysis_id"])
    return jsonify({"item": updated, "summary": summary})


@app.route("/profile", methods=["GET", "POST"])
def student_profile():
    """Smart Student Profile & Career Path Page."""
    user = get_active_user()
    branches = get_all_branches()
    all_roles = get_all_job_roles()
    known_skills = get_all_known_skills()
    branch_paths_map = get_all_branch_career_paths_map()
    branch_skills_map = get_all_branch_skills_map()

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip()
        college = (request.form.get("college") or "").strip()
        branch_val = (request.form.get("branch") or "Computer Science Engineering (CSE)").strip()
        current_semester = request.form.get("current_semester", type=int) or 6
        graduation_year = request.form.get("graduation_year", type=int) or 2026

        if not name or not email:
            flash("Full Name and Email are required.", "warning")
            return redirect(url_for("student_profile"))

        # Combine selected career interest checkboxes + optional custom interest text
        selected_interests = request.form.getlist("career_interests")
        custom_interest = (request.form.get("custom_career_interest") or "").strip()
        if custom_interest:
            for part in custom_interest.split(","):
                p = part.strip()
                if p and p not in selected_interests:
                    selected_interests.append(p)
        career_interests_str = ", ".join(selected_interests)

        # Preferred job role: either branch-recommended or cross-branch explored role
        preferred_role_id = request.form.get("preferred_role_id", type=int)
        explore_role_id = request.form.get("explore_role_id", type=int)
        chosen_role_id = explore_role_id or preferred_role_id
        chosen_role = get_job_role_by_id(chosen_role_id) if chosen_role_id else None
        preferred_career_path = (
            chosen_role["title"]
            if chosen_role
            else (request.form.get("preferred_career_path") or "").strip()
        )

        # Resolve canonical branch display name
        branch_obj = resolve_branch(branch_val)
        canonical_branch_name = branch_obj["name"] if branch_obj else branch_val

        ok, msg = update_student_profile(
            user_id=user["id"],
            name=name,
            email=email,
            college=college,
            branch=canonical_branch_name,
            current_semester=max(1, min(8, current_semester)),
            graduation_year=graduation_year,
            career_interests=career_interests_str,
            preferred_career_path=preferred_career_path,
            target_role_id=chosen_role["id"] if chosen_role else None,
        )
        if not ok:
            flash(msg, "danger")
            return redirect(url_for("student_profile"))

        # Optional quick-add technical skills submitted from profile form
        extra_skills_raw = (request.form.get("technical_skills_input") or "").strip()
        if extra_skills_raw:
            for item in extra_skills_raw.split(","):
                s = item.strip()
                if s:
                    canonical_sk, cat_sk = normalize_skill_name(s)
                    add_user_skill(
                        user["id"],
                        canonical_sk,
                        category=cat_sk,
                        source="manual",
                        confidence=1.0,
                        evidence="Added in Student Profile",
                    )

        # Dynamically sync or create analysis if target role & skills exist
        updated_skills = get_user_skills(user["id"])
        if chosen_role and updated_skills:
            latest = get_latest_analysis_for_user(user["id"])
            if latest and latest["role_id"] == chosen_role["id"]:
                sync_latest_analysis_for_user(user["id"])
            else:
                latest_res = get_latest_resume(user["id"])
                res_id = latest_res["id"] if latest_res else None
                result = analyze_skill_gap(updated_skills, chosen_role)
                recs = build_course_recommendations(result)
                roadmap = build_learning_roadmap(result, chosen_role)
                save_analysis(user["id"], res_id, chosen_role["id"], result, recs, roadmap)

        sync_student_learning_roadmap(user["id"])

        flash(
            f"Student profile saved for {name} ({canonical_branch_name}, Semester {current_semester}).",
            "success",
        )
        if request.form.get("after_save") == "stay":
            return redirect(url_for("student_profile"))
        return redirect(url_for("dashboard"))

    skills = get_user_skills(user["id"])
    user_skill_names = {s["skill_name"].lower() for s in skills}
    active_branch = resolve_branch(user.get("branch"))
    branch_code = active_branch["code"] if active_branch else "CSE"
    profile_completion = calculate_profile_completion(user, skills)
    selected_interests = [c.strip() for c in (user.get("career_interests") or "").split(",") if c.strip()]
    custom_interests = [c for c in selected_interests if c not in CAREER_INTEREST_OPTIONS]
    target_role = get_job_role_by_id(user["target_role_id"]) if user.get("target_role_id") else None

    return render_template(
        "profile.html",
        user=user,
        skills=skills,
        user_skill_names=user_skill_names,
        branches=branches,
        active_branch=active_branch,
        branch_code=branch_code,
        branch_paths_map=branch_paths_map,
        branch_skills_map=branch_skills_map,
        all_roles=all_roles,
        known_skills=known_skills,
        career_interest_options=CAREER_INTEREST_OPTIONS,
        selected_interests=selected_interests,
        custom_interests_text=", ".join(custom_interests),
        profile_completion=profile_completion,
        target_role=target_role,
    )


@app.route("/assessments")
def assessments_home():
    """Phase 2: Branch-Based Technical Skill Assessment Dashboard."""
    user = get_active_user()
    active_branch = resolve_branch(user.get("branch"))
    branch_code = active_branch["code"] if active_branch else "CSE"
    branch_topics = get_topics_for_branch(branch_code, user["id"])
    other_topics = get_other_topics(branch_code, user["id"])
    analytics = get_user_assessment_analytics(user["id"])
    recent_attempts = get_user_assessment_history(user["id"], limit=5)

    return render_template(
        "assessments.html",
        user=user,
        active_branch=active_branch,
        branch_topics=branch_topics,
        other_topics=other_topics,
        analytics=analytics,
        recent_attempts=recent_attempts,
    )


@app.route("/assessments/start", methods=["POST"])
def start_assessment():
    """Create a fresh technical assessment attempt for the active student."""
    user = get_active_user()
    topic_id = request.form.get("topic_id", type=int)
    difficulty = (request.form.get("difficulty") or "Beginner").strip()

    if not topic_id:
        flash("Please choose an assessment topic.", "warning")
        return redirect(url_for("assessments_home"))

    attempt_id, err = start_assessment_attempt(user["id"], topic_id, difficulty)
    if not attempt_id:
        flash(err or "Could not start assessment.", "danger")
        return redirect(url_for("assessments_home"))

    return redirect(url_for("take_assessment_quiz", attempt_id=attempt_id))


@app.route("/assessments/quiz/<int:attempt_id>")
def take_assessment_quiz(attempt_id: int):
    """Interactive one-question-at-a-time quiz view (answers hidden from frontend)."""
    user = get_active_user()
    attempt = get_quiz_attempt_for_user(attempt_id, user["id"])
    if not attempt:
        flash("Assessment not found or you do not have permission to access it.", "danger")
        return redirect(url_for("assessments_home"))

    if attempt["status"] == "completed":
        flash("This assessment has already been submitted. Showing your saved results.", "info")
        return redirect(url_for("assessment_result", attempt_id=attempt_id))

    return render_template("quiz.html", user=user, attempt=attempt)


@app.route("/assessments/submit/<int:attempt_id>", methods=["POST"])
def submit_assessment(attempt_id: int):
    """Backend grading endpoint with duplicate-submission guard and skill gap sync."""
    user = get_active_user()

    if request.is_json:
        payload = request.get_json(silent=True) or {}
        answers = payload.get("answers") or {}
        elapsed = payload.get("elapsed_seconds")
    else:
        answers = {}
        for key, val in request.form.items():
            if key.startswith("q_"):
                answers[key[2:]] = val
        elapsed = request.form.get("elapsed_seconds", type=int)

    result, already_submitted, msg = submit_assessment_attempt(
        attempt_id=attempt_id,
        user_id=user["id"],
        submitted_answers=answers,
        client_elapsed_seconds=elapsed,
    )

    if not result:
        if request.is_json:
            return jsonify({"error": msg}), 403
        flash(msg, "danger")
        return redirect(url_for("assessments_home"))

    if not already_submitted:
        sync_latest_analysis_for_user(user["id"])

    result_url = url_for("assessment_result", attempt_id=attempt_id)
    if request.is_json:
        return jsonify({"redirect_url": result_url, "already_submitted": already_submitted})

    flash(msg, "info" if already_submitted else "success")
    return redirect(result_url)


@app.route("/assessments/result/<int:attempt_id>")
def assessment_result(attempt_id: int):
    """Detailed assessment result page strictly restricted to the owning student."""
    user = get_active_user()
    result = get_attempt_result(attempt_id, user["id"])
    if not result:
        flash("Assessment result not found or access denied.", "danger")
        return redirect(url_for("assessments_home"))

    if result["status"] != "completed":
        return redirect(url_for("take_assessment_quiz", attempt_id=attempt_id))

    analytics = get_user_assessment_analytics(user["id"])
    return render_template("assessment_result.html", user=user, result=result, analytics=analytics)


@app.route("/assessments/history")
def assessment_history():
    """Student-isolated Assessment History & Analytics page."""
    user = get_active_user()
    history = get_user_assessment_history(user["id"], limit=50)
    analytics = get_user_assessment_analytics(user["id"])

    return render_template(
        "assessment_history.html",
        user=user,
        history=history,
        analytics=analytics,
    )


@app.route("/api/branch/<branch_code>/data")
def api_branch_data(branch_code: str):
    """Return branch-specific career paths and categorized skills as JSON."""
    branch = resolve_branch(branch_code)
    if not branch:
        return jsonify({"error": "Branch not found."}), 404
    return jsonify(
        {
            "branch": branch,
            "career_paths": get_career_paths_for_branch(branch["code"]),
            "skills": get_branch_skills(branch["code"])["grouped"],
        }
    )


@app.route("/profile/switch/<int:user_id>")
def switch_profile(user_id: int):
    """Switch active student profile for demo or multi-student usage."""
    user = get_user_by_id(user_id)
    if user:
        session["user_id"] = user["id"]
        flash(f"Switched active student profile to {user['name']}.", "info")
    return redirect(request.referrer or url_for("dashboard"))


@app.route("/profile/create", methods=["POST"])
def create_profile():
    """Create a new student profile and activate it."""
    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip()
    college = (request.form.get("college") or "").strip()
    branch_raw = (request.form.get("branch") or "Computer Science Engineering (CSE)").strip()
    branch_obj = resolve_branch(branch_raw)
    branch = branch_obj["name"] if branch_obj else branch_raw
    current_semester = request.form.get("current_semester", type=int) or 6
    grad_year = request.form.get("graduation_year", type=int) or 2026

    if not name or not email:
        flash("Name and email are required to create a student profile.", "warning")
        return redirect(request.referrer or url_for("dashboard"))

    uid = create_user(
        name=name,
        email=email,
        college=college,
        branch=branch,
        graduation_year=grad_year,
        current_semester=current_semester,
    )
    session["user_id"] = uid
    flash(f"Profile active for {name}. Complete your career interests or upload a resume!", "success")
    return redirect(url_for("student_profile"))


@app.route("/download-sample/<path:filename>")
def download_sample_resume(filename: str):
    """Allow downloading sample PDF/DOCX resumes for testing or demo presentations."""
    safe_name = secure_filename(filename)
    return send_from_directory(app.config["UPLOAD_FOLDER"], safe_name, as_attachment=True)


# ---------------------------------------------------------------------------
# Entry Login & HR Portal (Expo Prototype) Routes
# ---------------------------------------------------------------------------

def _require_hr_login():
    """Ensure HR recruiter session is active before accessing HR portal pages."""
    if not session.get("hr_logged_in"):
        flash("Please sign in to access the HR Portal.", "warning")
        return redirect(url_for("hr_login"))
    return None


@app.route("/login", methods=["GET", "POST"])
def login_page():
    """Dedicated Student Portal Login Page."""
    if request.args.get("portal") == "hr":
        return redirect(url_for("hr_login"))

    all_users = get_all_users()
    branches = get_all_branches()

    if request.method == "POST":
        portal_type = request.form.get("portal_type", "student")
        if portal_type == "hr":
            return hr_login()

        student_name = (request.form.get("student_name") or "").strip()
        student_email = (request.form.get("student_email") or "").strip().lower()
        branch_raw = (request.form.get("student_branch") or "Computer Science Engineering (CSE)").strip()
        semester = request.form.get("student_semester", type=int) or 6
        selected_user_id = request.form.get("student_user_id", type=int)

        existing_match = next(
            (u for u in all_users if student_email and (u.get("email") or "").lower() == student_email),
            None,
        )
        if existing_match:
            session["user_id"] = existing_match["id"]
            flash(f"Welcome back, {existing_match['name']}!", "success")
            return redirect(url_for("dashboard"))

        if "@" in student_email:
            branch_obj = resolve_branch(branch_raw)
            branch_name = branch_obj["name"] if branch_obj else branch_raw
            display_name = student_name or student_email.split("@")[0].replace(".", " ").title()
            uid = create_user(
                name=display_name,
                email=student_email,
                branch=branch_name,
                current_semester=max(1, min(8, semester)),
            )
            session["user_id"] = uid
            flash(
                f"Welcome, {display_name}! Complete your skills or upload a resume to get started.",
                "success",
            )
            return redirect(url_for("student_profile"))

        if selected_user_id:
            target_user = get_user_by_id(selected_user_id)
            if target_user:
                session["user_id"] = target_user["id"]
                flash(f"Signed in as {target_user['name']}.", "success")
                return redirect(url_for("dashboard"))

        flash("Please enter a valid Email Address to sign in.", "warning")
        return redirect(url_for("login_page"))

    return render_template("login.html", branches=branches)


@app.route("/hr/login", methods=["GET", "POST"])
def hr_login():
    """Dedicated HR Portal Login page."""
    if request.method == "GET":
        return render_template("hr/login.html")

    hr_name = (request.form.get("hr_name") or "").strip()
    hr_company = (request.form.get("hr_company") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = (request.form.get("password") or "").strip()

    if "@" not in email or len(password) < 3:
        flash("Please enter a valid Work Email and Password (at least 3 characters).", "warning")
        return redirect(url_for("hr_login"))

    display_name = hr_name or email.split("@")[0].replace(".", " ").title()
    display_company = hr_company or "Hiring Partner"

    session["hr_logged_in"] = True
    session["hr_profile"] = {
        "name": display_name,
        "email": email,
        "company": display_company,
    }
    get_hr_shortlisted_ids(session)
    session.modified = True
    flash(f"Welcome to SkillBridge AI HR Portal, {display_name}!", "success")
    return redirect(url_for("hr_dashboard"))


@app.route("/hr/logout")
def hr_logout():
    """Log out of the HR Portal session."""
    session.pop("hr_logged_in", None)
    session.pop("hr_profile", None)
    flash("Logged out of HR Portal.", "info")
    return redirect(url_for("hr_login"))


@app.route("/hr")
@app.route("/hr/dashboard")
def hr_dashboard():
    """Modern HR Dashboard displaying illustrative demo hiring metrics and pipeline charts."""
    guard = _require_hr_login()
    if guard:
        return guard

    jobs = get_hr_demo_jobs(session)
    candidates = get_hr_candidates_with_status(session)
    screened_count = sum(1 for c in candidates if c["screened"])
    shortlisted_list = [c for c in candidates if c["is_shortlisted"]]

    return render_template(
        "hr/dashboard.html",
        total_jobs=len(jobs),
        total_candidates=len(candidates),
        resumes_screened=screened_count,
        shortlisted_count=len(shortlisted_list),
        jobs=jobs,
        candidates=candidates,
        shortlisted_candidates=shortlisted_list[:5],
    )


@app.route("/hr/jobs", methods=["GET", "POST"])
def hr_jobs():
    """HR Job Vacancies page with 4 curated job cards and session-based Post a Job form."""
    guard = _require_hr_login()
    if guard:
        return guard

    if request.method == "POST":
        job_title = (request.form.get("job_title") or "").strip()
        company = (request.form.get("company") or "Hiring Partner").strip()
        description = (request.form.get("description") or "").strip()
        skills_raw = (request.form.get("required_skills") or "").strip()
        experience_level = (request.form.get("experience_level") or "0–2 Years (Entry Level)").strip()
        location = (request.form.get("location") or "Bengaluru, India (Hybrid)").strip()

        if not job_title or not skills_raw:
            flash("Please provide both a Job Title and Required Skills.", "warning")
            return redirect(url_for("hr_jobs"))

        skills_list = [s.strip() for s in skills_raw.split(",") if s.strip()]
        custom_jobs = list(session.get("hr_custom_jobs") or [])
        custom_jobs.append(
            {
                "id": f"custom-{len(custom_jobs) + 1}-{uuid.uuid4().hex[:6]}",
                "title": job_title,
                "company": company,
                "required_skills": skills_list,
                "experience_level": experience_level,
                "location": location,
                "description": description or f"Open engineering role for {job_title}.",
                "is_custom": True,
            }
        )
        session["hr_custom_jobs"] = custom_jobs
        session.modified = True
        flash(f"Posted job vacancy '{job_title}' at {company}!", "success")
        return redirect(url_for("hr_jobs"))

    jobs = get_hr_demo_jobs(session)
    all_candidates = get_hr_candidates_with_status(session)
    candidate_counts = {}
    for j in jobs:
        candidate_counts[j["title"]] = sum(1 for c in all_candidates if c["job_applied"].lower() == j["title"].lower())

    return render_template("hr/jobs.html", jobs=jobs, candidate_counts=candidate_counts)


@app.route("/hr/screening")
def hr_screening():
    """Illustrative Resume Screening page with sample candidates, match % and Shortlist actions."""
    guard = _require_hr_login()
    if guard:
        return guard

    selected_job = (request.args.get("job") or "ALL").strip()
    jobs = get_hr_demo_jobs(session)
    candidates = get_hr_candidates_with_status(session, job_filter=selected_job)

    return render_template(
        "hr/screening.html",
        jobs=jobs,
        candidates=candidates,
        selected_job=selected_job,
        total_all_candidates=len(DEMO_HR_CANDIDATES),
    )


@app.route("/hr/shortlisted")
def hr_shortlisted():
    """Shortlisted Candidates view showing HR selections during the demo session."""
    guard = _require_hr_login()
    if guard:
        return guard

    candidates = [c for c in get_hr_candidates_with_status(session) if c["is_shortlisted"]]
    return render_template("hr/shortlisted.html", candidates=candidates)


@app.route("/hr/shortlist/toggle", methods=["POST"])
def hr_toggle_shortlist():
    """Add or remove an illustrative candidate from the HR session shortlist."""
    guard = _require_hr_login()
    if guard:
        return guard

    candidate_id = request.form.get("candidate_id", type=int)
    action = (request.form.get("action") or "toggle").strip().lower()
    candidate = next((c for c in DEMO_HR_CANDIDATES if c["id"] == candidate_id), None)

    if not candidate:
        flash("Selected demo candidate was not found.", "warning")
        return redirect(request.referrer or url_for("hr_screening"))

    shortlisted = list(get_hr_shortlisted_ids(session))
    if action == "shortlist":
        if candidate_id not in shortlisted:
            shortlisted.append(candidate_id)
        flash(f"Shortlisted {candidate['name']} for {candidate['job_applied']}.", "success")
    elif action == "remove":
        if candidate_id in shortlisted:
            shortlisted.remove(candidate_id)
        flash(f"Removed {candidate['name']} from Shortlisted Candidates.", "info")
    else:
        if candidate_id in shortlisted:
            shortlisted.remove(candidate_id)
            flash(f"Removed {candidate['name']} from Shortlisted Candidates.", "info")
        else:
            shortlisted.append(candidate_id)
            flash(f"Shortlisted {candidate['name']} for {candidate['job_applied']}.", "success")

    session["hr_shortlisted_ids"] = shortlisted
    session.modified = True
    next_url = request.form.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(request.referrer or url_for("hr_screening"))


# Initialize SQLite database and seed curated roles, courses, and sample student profiles
init_db()
seed_database()


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        print("\n" + "=" * 60)
        print("  SkillBridge AI is running!")
        print("  Open in your browser: http://127.0.0.1:5000")
        print("  (Keep this terminal open while using the app. Press CTRL+C to stop.)")
        print("=" * 60 + "\n")
        if os.environ.get("NO_BROWSER") != "1":
            threading.Timer(1.2, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=True, use_reloader=True, host="127.0.0.1", port=5000)
