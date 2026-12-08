"""Streamlit Cloud entrypoint for SkillBridge AI reusing all backend modules."""

from __future__ import annotations

import os
import tempfile
import uuid

import pandas as pd
import streamlit as st

from modules.assessment_engine import (
    get_attempt_result,
    get_quiz_attempt_for_user,
    get_topics_for_branch,
    get_user_assessment_analytics,
    get_user_assessment_history,
    start_assessment_attempt,
    submit_assessment_attempt,
)
from modules.branch_data import CAREER_INTEREST_OPTIONS
from modules.database import (
    add_user_skill,
    calculate_profile_completion,
    create_user,
    get_all_branches,
    get_all_job_roles,
    get_all_users,
    get_branch_skills,
    get_career_paths_for_branch,
    get_job_role_by_id,
    get_latest_analysis_for_user,
    get_latest_resume,
    get_user_by_id,
    get_user_skills,
    init_db,
    remove_user_skill,
    replace_user_skills_from_resume,
    resolve_branch,
    save_analysis,
    save_resume,
    update_analysis_in_place,
    update_student_profile,
)
from modules.hr_demo_data import (
    DEMO_HR_CANDIDATES,
    get_hr_candidates_with_status,
    get_hr_demo_jobs,
    get_hr_shortlisted_ids,
)
from modules.nlp_extractor import (
    extract_skills_from_text,
    get_all_known_skills,
    normalize_skill_name,
)
from modules.phase3_engine import (
    VALID_DIFFICULTIES,
    VALID_PROJECT_STATUSES,
    add_custom_project_for_student,
    delete_student_project,
    get_learning_resources,
    get_student_learning_roadmap,
    get_student_projects_with_stats,
    recommend_projects_for_student,
    save_project_for_student,
    sync_student_learning_roadmap,
    toggle_student_learning_topic,
    update_student_project,
)
from modules.recommender import build_course_recommendations, build_learning_roadmap
from modules.resume_parser import extract_resume_text
from modules.seed_data import SAMPLE_RESUMES, seed_database
from modules.skill_matcher import analyze_skill_gap

st.set_page_config(
    page_title="SkillBridge AI — Skill Gap & Career Readiness",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def bootstrap_database() -> bool:
    """Initialize and seed SQLite once per Streamlit server lifecycle."""
    os.makedirs("uploads", exist_ok=True)
    init_db()
    seed_database()
    return True


bootstrap_database()

# Navy / Sky-Blue / Purple SaaS styling matching Flask static/css/style.css
st.markdown(
    """
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <style>
      html, body, [class*="css"] {
        font-family: "Inter", system-ui, -apple-system, sans-serif;
      }
      h1, h2, h3, h4, h5, h6 {
        font-family: "Plus Jakarta Sans", "Inter", sans-serif !important;
        letter-spacing: -0.02em;
      }
      [data-testid="stAppViewContainer"] {
        background-color: #f8fafc;
      }
      [data-testid="stHeader"] {
        background: rgba(248, 250, 252, 0.85);
        backdrop-filter: blur(8px);
      }

      /* Dark Navy Sidebar matching Flask .app-sidebar */
      [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #070d1f 0%, #0b132b 60%, #142142 100%) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.08);
      }
      [data-testid="stSidebar"] * {
        color: rgba(255, 255, 255, 0.9) !important;
      }
      [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label {
        padding: 0.45rem 0.75rem;
        border-radius: 10px;
        margin-bottom: 0.2rem;
        transition: all 0.2s ease;
      }
      [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label:hover {
        background: rgba(255, 255, 255, 0.08);
      }
      [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label[data-checked="true"],
      [data-testid="stSidebar"] .stRadio > div[role="radiogroup"] > label:has(input:checked) {
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.22), rgba(124, 58, 237, 0.32));
        border: 1px solid rgba(56, 189, 248, 0.4);
      }
      [data-testid="stSidebar"] button {
        background: rgba(255, 255, 255, 0.08) !important;
        border: 1px solid rgba(56, 189, 248, 0.35) !important;
        color: #ffffff !important;
        border-radius: 10px !important;
      }
      [data-testid="stSidebar"] button:hover {
        background: rgba(56, 189, 248, 0.2) !important;
      }

      /* Signature Primary Gradient Buttons (.btn-ai-primary) */
      button[kind="primary"], [data-testid="stFormSubmitButton"] button[kind="primary"] {
        background: linear-gradient(135deg, #0ea5e9, #7c3aed) !important;
        border: none !important;
        color: #ffffff !important;
        border-radius: 11px !important;
        font-weight: 600 !important;
        box-shadow: 0 6px 16px rgba(124, 58, 237, 0.24) !important;
        transition: transform 0.15s ease, box-shadow 0.15s ease !important;
      }
      button[kind="primary"]:hover {
        transform: translateY(-1px);
        box-shadow: 0 8px 20px rgba(124, 58, 237, 0.32) !important;
      }
      button[kind="secondary"] {
        border-radius: 11px !important;
        border: 1px solid #cbd5e1 !important;
        background: #ffffff !important;
        color: #0b132b !important;
        font-weight: 600 !important;
      }

      /* KPI Metric Cards */
      [data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 1rem 1.15rem;
        box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
      }
      [data-testid="stMetricLabel"] {
        color: #64748b !important;
        font-weight: 600 !important;
      }
      [data-testid="stMetricValue"] {
        color: #0b132b !important;
        font-weight: 800 !important;
      }

      /* SaaS Hero, Cards & Journey Stepper */
      .sb-hero {
        background: radial-gradient(circle at 18% 20%, rgba(56, 189, 248, 0.22), transparent 45%),
                    radial-gradient(circle at 82% 15%, rgba(124, 58, 237, 0.30), transparent 48%),
                    linear-gradient(125deg, #070d1f 0%, #0b132b 55%, #1e2f5c 100%);
        color: #ffffff;
        padding: 1.65rem 1.85rem;
        border-radius: 18px;
        margin-bottom: 1.25rem;
        box-shadow: 0 10px 28px rgba(11, 19, 43, 0.16);
      }
      .sb-brand-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.6rem;
        margin-bottom: 0.75rem;
      }
      .sb-brand-icon {
        width: 38px;
        height: 38px;
        border-radius: 11px;
        background: linear-gradient(135deg, #38bdf8, #7c3aed);
        display: inline-grid;
        place-items: center;
        color: #fff;
        font-size: 1.1rem;
        box-shadow: 0 6px 16px rgba(124, 58, 237, 0.35);
      }
      .sb-stepper {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-bottom: 1.1rem;
      }
      .sb-step {
        padding: 0.42rem 0.85rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        color: #475569;
      }
      .sb-step.active {
        background: linear-gradient(135deg, #0ea5e9, #7c3aed);
        border-color: transparent;
        color: #ffffff;
        box-shadow: 0 4px 12px rgba(124, 58, 237, 0.22);
      }
      .sb-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 1.15rem 1.3rem;
        margin-bottom: 0.9rem;
        box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
      }
      .sb-pill {
        display: inline-block;
        padding: 0.22rem 0.65rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin: 0.15rem 0.2rem 0.15rem 0;
      }
      .sb-pill-green { background: #d1fae5; color: #065f46; }
      .sb-pill-yellow { background: #fef3c7; color: #92400e; }
      .sb-pill-red { background: #fee2e2; color: #991b1b; }
      .sb-pill-blue { background: #e0f2fe; color: #075985; }
      .sb-pill-purple { background: #ede9fe; color: #5b21b6; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _sync_user_state(user_id: int) -> None:
    """Sync latest skill gap analysis and adaptive roadmap after student updates."""
    sync_student_learning_roadmap(user_id)
    latest = get_latest_analysis_for_user(user_id)
    if not latest:
        return
    role = get_job_role_by_id(latest["role_id"])
    skills = get_user_skills(user_id)
    if not role:
        return
    result = analyze_skill_gap(skills, role)
    recs = build_course_recommendations(result)
    roadmap = build_learning_roadmap(result, role)
    update_analysis_in_place(latest["id"], result, recs, roadmap)
    sync_student_learning_roadmap(user_id)


def _init_session_defaults() -> None:
    defaults = {
        "auth_mode": None,  # None | "student" | "hr"
        "login_screen": "student",  # "student" | "hr"
        "student_user_id": None,
        "hr_logged_in": False,
        "hr_profile": {},
        "hr_custom_jobs": [],
        "active_quiz_attempt_id": None,
        "last_quiz_result_id": None,
        "hr_screening_job_filter": "ALL",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


_init_session_defaults()


# ---------------------------------------------------------------------------
# Entry / Login Screens (Separate Student & HR Login)
# ---------------------------------------------------------------------------

def render_login_gateway() -> None:
    st.markdown(
        """
        <div class="sb-hero">
          <h2 style="margin:0;">🧭 SkillBridge AI</h2>
          <p style="margin:0.4rem 0 0 0; opacity:0.85;">
            Branch-Aware Skill Gap Analysis, Technical Skill Verification, Learning Roadmaps, Projects &amp; HR Recruitment Portal
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3 = st.columns([1, 1, 3])
    with c1:
        if st.button("🎓 Student Login", use_container_width=True, type="primary" if st.session_state.login_screen == "student" else "secondary"):
            st.session_state.login_screen = "student"
            st.rerun()
    with c2:
        if st.button("🏢 HR Portal Login", use_container_width=True, type="primary" if st.session_state.login_screen == "hr" else "secondary"):
            st.session_state.login_screen = "hr"
            st.rerun()

    st.divider()

    if st.session_state.login_screen == "student":
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            st.subheader("🎓 Student Portal Login")
            st.caption("Sign in with your details to access your profile, resume analyzer, assessments, projects, and roadmap.")
            branches = get_all_branches()
            branch_names = [b["name"] for b in branches]

            with st.form("student_login_form"):
                s_name = st.text_input("Full Name", placeholder="e.g., Nayana H N")
                s_email = st.text_input("Email Address *", placeholder="e.g., student@college.edu")
                col_b, col_s = st.columns([2, 1])
                with col_b:
                    s_branch = st.selectbox("Engineering Branch", branch_names)
                with col_s:
                    s_sem = st.selectbox("Semester", list(range(1, 9)), index=5)
                submitted = st.form_submit_button("Sign In to Student Portal", type="primary", use_container_width=True)

            if submitted:
                clean_email = (s_email or "").strip().lower()
                if "@" not in clean_email:
                    st.warning("Please enter a valid Email Address.")
                else:
                    existing = next(
                        (u for u in get_all_users() if (u.get("email") or "").lower() == clean_email),
                        None,
                    )
                    if existing:
                        st.session_state.student_user_id = existing["id"]
                        st.session_state.auth_mode = "student"
                        st.success(f"Welcome back, {existing['name']}!")
                        st.rerun()
                    else:
                        display_name = (s_name or "").strip() or clean_email.split("@")[0].replace(".", " ").title()
                        uid = create_user(
                            name=display_name,
                            email=clean_email,
                            branch=s_branch,
                            current_semester=int(s_sem),
                        )
                        st.session_state.student_user_id = uid
                        st.session_state.auth_mode = "student"
                        st.success(f"Welcome, {display_name}! Your profile is ready.")
                        st.rerun()
    else:
        _, mid, _ = st.columns([1, 2, 1])
        with mid:
            st.subheader("🏢 HR Portal Login")
            st.caption("Sign in to manage job vacancies, screen candidate skill matches, and shortlist applicants.")
            with st.form("hr_login_form"):
                col_n, col_c = st.columns(2)
                with col_n:
                    hr_name = st.text_input("Full Name", placeholder="e.g., Priya Nair")
                with col_c:
                    hr_company = st.text_input("Company", placeholder="e.g., TechCorp India")
                hr_email = st.text_input("Work Email *", placeholder="e.g., hr@company.com")
                hr_pw = st.text_input("Password *", type="password", placeholder="Min 3 characters")
                hr_sub = st.form_submit_button("Sign In to HR Portal", type="primary", use_container_width=True)

            if hr_sub:
                clean_email = (hr_email or "").strip().lower()
                clean_pw = (hr_pw or "").strip()
                if "@" not in clean_email or len(clean_pw) < 3:
                    st.warning("Please enter a valid Work Email and Password (at least 3 characters).")
                else:
                    display_name = (hr_name or "").strip() or clean_email.split("@")[0].replace(".", " ").title()
                    display_company = (hr_company or "").strip() or "Hiring Partner"
                    st.session_state.hr_logged_in = True
                    st.session_state.hr_profile = {
                        "name": display_name,
                        "email": clean_email,
                        "company": display_company,
                    }
                    get_hr_shortlisted_ids(st.session_state)
                    st.session_state.auth_mode = "hr"
                    st.rerun()


# ---------------------------------------------------------------------------
# Student Portal Views
# ---------------------------------------------------------------------------

def render_student_portal() -> None:
    user = get_user_by_id(st.session_state.student_user_id or 1)
    if not user:
        st.session_state.auth_mode = None
        st.rerun()
        return

    with st.sidebar:
        st.markdown(
            """
            <div class="sb-brand-badge">
              <div class="sb-brand-icon"><i class="bi bi-compass-fill"></i></div>
              <div>
                <div style="font-weight:800; font-size:1.05rem; line-height:1.1;">SkillBridge AI</div>
                <div style="font-size:0.72rem; color:#38bdf8;">Career Readiness Engine</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(f"**{user['name']}**\n\n{user['branch']} • Sem {user.get('current_semester') or 6}")
        page = st.radio(
            "Student Navigation",
            [
                "Dashboard",
                "My Profile",
                "Resume & Skills",
                "Skill Assessments",
                "Skill Gap Analysis",
                "Learning Roadmap",
                "Project Picks",
                "My Projects",
                "Learning Resources",
            ],
        )
        st.divider()
        if st.button("🏢 Switch to HR Portal", use_container_width=True):
            st.session_state.auth_mode = None
            st.session_state.login_screen = "hr"
            st.rerun()
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.auth_mode = None
            st.session_state.student_user_id = None
            st.rerun()

    skills = get_user_skills(user["id"])
    latest_analysis = get_latest_analysis_for_user(user["id"])
    active_branch = resolve_branch(user.get("branch")) or {"code": "CSE", "name": user.get("branch"), "short_label": "CSE"}
    assessment_analytics = get_user_assessment_analytics(user["id"])
    verified_count = sum(1 for s in skills if s.get("verified_by_assessment"))

    # 5-Step Journey Stepper Pill Strip
    step_groups = [
        ("1. Profile & Skills", {"My Profile", "Resume & Skills"}),
        ("2. Verify Skills", {"Skill Assessments"}),
        ("3. Skill Gap", {"Skill Gap Analysis"}),
        ("4. Projects", {"Project Picks", "My Projects"}),
        ("5. Roadmap & Resources", {"Learning Roadmap", "Learning Resources"}),
    ]
    step_html = "".join(
        f'<span class="sb-step {"active" if page in pages else ""}">{label}</span>'
        for label, pages in step_groups
    )
    st.markdown(f'<div class="sb-stepper">{step_html}</div>', unsafe_allow_html=True)

    if page == "Dashboard":
        st.markdown(
            f"""
            <div class="sb-hero">
              <div style="font-size:0.85rem; opacity:0.85;">{active_branch['name']} • Semester {user.get('current_semester') or 6} • Class of {user.get('graduation_year') or 2026}</div>
              <h2 style="margin:0.2rem 0;">Welcome, {user['name']}!</h2>
              <div style="font-size:0.95rem; opacity:0.9;">
                Target Role: <b>{latest_analysis['role_title'] if latest_analysis else (user.get('preferred_career_path') or 'Not Selected Yet')}</b>
                {f" — Coverage: <b>{latest_analysis['coverage_percentage']}%</b> ({latest_analysis['readiness_level']})" if latest_analysis else ""}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        roadmap_summary = get_student_learning_roadmap(user["id"])
        proj_stats = get_student_projects_with_stats(user["id"])["stats"]

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Technical Skills", len(skills), f"{verified_count} quiz-verified")
        k2.metric("Job Readiness", f"{latest_analysis['coverage_percentage'] if latest_analysis else 0}%", latest_analysis["readiness_level"] if latest_analysis else "Run Analysis")
        k3.metric("Assessment Avg", f"{assessment_analytics['average_score']}%" if assessment_analytics["total_attempts"] else "--", f"{assessment_analytics['total_attempts']} attempt(s)")
        k4.metric("Learning Roadmap", f"{roadmap_summary['progress_percentage']}%", f"{proj_stats['total']} saved project(s)")

        col_l, col_r = st.columns(2)
        with col_l:
            st.subheader("Skill Coverage Breakdown")
            if latest_analysis:
                chart_df = pd.DataFrame(
                    {
                        "Status": ["Matched (1.0)", "Partial (0.5)", "Missing (0.0)"],
                        "Count": [latest_analysis["matched_count"], latest_analysis["partial_count"], latest_analysis["missing_count"]],
                    }
                ).set_index("Status")
                st.bar_chart(chart_df)
            else:
                st.info("Upload your resume or add skills and run a Skill Gap Analysis to view coverage charts.")

        with col_r:
            st.subheader("Top Recommended Projects")
            recs = recommend_projects_for_student(user)["top_recommended"][:3]
            for p in recs:
                reason = p["recommendation_reasons"][0] if p["recommendation_reasons"] else p["short_description"]
                st.markdown(
                    f"""
                    <div class="sb-card">
                      <b>{p['title']}</b> <span class="sb-pill sb-pill-purple">{p['difficulty']}</span>
                      <span class="sb-pill sb-pill-blue">Score {p['match_score']}</span><br/>
                      <small style="color:#475569;">{reason}</small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    elif page == "My Profile":
        st.header("👤 Student Profile & Career Path")
        branches = get_all_branches()
        all_roles = get_all_job_roles()
        comp = calculate_profile_completion(user, skills)
        st.progress(comp["percentage"] / 100.0, text=f"Profile Completion: {comp['percentage']}% ({comp['completed_count']}/{comp['total_count']})")

        with st.form("profile_form"):
            c1, c2 = st.columns(2)
            with c1:
                p_name = st.text_input("Full Name *", value=user.get("name", ""))
                p_email = st.text_input("Email *", value=user.get("email", ""))
                p_college = st.text_input("Engineering College", value=user.get("college", ""))
            with c2:
                branch_names = [b["name"] for b in branches]
                cur_b_idx = branch_names.index(active_branch["name"]) if active_branch["name"] in branch_names else 0
                p_branch = st.selectbox("Engineering Branch", branch_names, index=cur_b_idx)
                p_sem = st.slider("Current Semester", 1, 8, int(user.get("current_semester") or 6))
                p_grad = st.number_input("Graduation Year", min_value=2024, max_value=2032, value=int(user.get("graduation_year") or 2026))

            existing_interests = [i.strip() for i in (user.get("career_interests") or "").split(",") if i.strip()]
            sel_interests = st.multiselect("Career Interests", sorted(set(CAREER_INTEREST_OPTIONS + existing_interests)), default=existing_interests)

            role_titles = ["(Keep / Choose Role)"] + [r["title"] for r in all_roles]
            cur_role = get_job_role_by_id(user["target_role_id"]) if user.get("target_role_id") else None
            r_idx = role_titles.index(cur_role["title"]) if cur_role and cur_role["title"] in role_titles else 0
            p_role_title = st.selectbox("Preferred Job Role", role_titles, index=r_idx)
            quick_skills = st.text_input("Quick-Add Technical Skills (comma-separated)", placeholder="e.g., Python, SQL, Git")

            save_btn = st.form_submit_button("Save Profile", type="primary")

        if save_btn:
            chosen_role = next((r for r in all_roles if r["title"] == p_role_title), None)
            ok, msg = update_student_profile(
                user_id=user["id"],
                name=p_name,
                email=p_email,
                college=p_college,
                branch=p_branch,
                current_semester=int(p_sem),
                graduation_year=int(p_grad),
                career_interests=", ".join(sel_interests),
                preferred_career_path=chosen_role["title"] if chosen_role else (user.get("preferred_career_path") or ""),
                target_role_id=chosen_role["id"] if chosen_role else None,
            )
            if ok:
                if quick_skills.strip():
                    for item in quick_skills.split(","):
                        if item.strip():
                            can, cat = normalize_skill_name(item.strip())
                            add_user_skill(user["id"], can, category=cat, source="manual", confidence=1.0, evidence="Added in Student Profile")
                _sync_user_state(user["id"])
                st.success("Profile saved successfully!")
                st.rerun()
            else:
                st.error(msg)

    elif page == "Resume & Skills":
        st.header("📄 Resume Upload & NLP Skill Extraction")
        col_up, col_man = st.columns([3, 2])
        with col_up:
            uploaded = st.file_uploader("Upload Resume (.pdf, .docx, .txt)", type=["pdf", "docx", "txt"])
            pasted = st.text_area("Or Paste Resume Text", height=130, placeholder="Paste resume summary, projects, and skills...")
            preserve = st.checkbox("Preserve existing manual & quiz-verified skills", value=True)
            if st.button("Extract Skills with spaCy & NLTK", type="primary"):
                raw_text, fname, ftype = "", "pasted_resume.txt", "TEXT"
                if uploaded is not None:
                    ext = os.path.splitext(uploaded.name)[1].lower()
                    tmp_path = os.path.join(tempfile.gettempdir(), f"{uuid.uuid4().hex}{ext}")
                    with open(tmp_path, "wb") as f:
                        f.write(uploaded.getbuffer())
                    try:
                        raw_text, ftype = extract_resume_text(tmp_path)
                        fname = uploaded.name
                    finally:
                        if os.path.exists(tmp_path):
                            os.remove(tmp_path)
                elif pasted.strip():
                    raw_text = pasted.strip()
                if not raw_text.strip():
                    st.warning("Please upload a selectable PDF/DOCX file or paste resume text.")
                else:
                    rid = save_resume(user["id"], fname, fname, ftype, raw_text)
                    extracted = extract_skills_from_text(raw_text)
                    replace_user_skills_from_resume(user["id"], rid, extracted, preserve_manual=preserve)
                    _sync_user_state(user["id"])
                    st.success(f"Extracted {len(extracted)} skills from '{fname}'!")
                    st.rerun()

        with col_man:
            st.subheader("Manage Skills")
            known = sorted({k["name"] for k in get_all_known_skills()})
            add_sel = st.text_input("Add Skill Manually", placeholder="e.g., Docker, React, SQL")
            if st.button("Add Skill"):
                if add_sel.strip():
                    can, cat = normalize_skill_name(add_sel.strip())
                    add_user_skill(user["id"], can, category=cat, source="manual", confidence=1.0)
                    _sync_user_state(user["id"])
                    st.success(f"Added {can}!")
                    st.rerun()

            if skills:
                rem = st.selectbox("Remove a Skill", [s["skill_name"] for s in skills])
                if st.button("Remove Selected Skill"):
                    remove_user_skill(user["id"], rem)
                    _sync_user_state(user["id"])
                    st.rerun()

        st.divider()
        st.subheader(f"Your Current Skills ({len(skills)})")
        if skills:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Skill": s["skill_name"],
                            "Category": s["category"],
                            "Proficiency": s.get("proficiency_level", "Self-Reported"),
                            "Verified": "Yes" if s.get("verified_by_assessment") else "No",
                            "Score %": s.get("assessment_score") if s.get("assessment_score") is not None else "-",
                            "Evidence": s.get("evidence", ""),
                        }
                        for s in skills
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )

    elif page == "Skill Assessments":
        st.header("✅ Technical Skill Verification Center")
        topics = get_topics_for_branch(active_branch["code"], user["id"])

        if st.session_state.active_quiz_attempt_id:
            quiz_data = get_quiz_attempt_for_user(st.session_state.active_quiz_attempt_id, user["id"])
            if quiz_data and quiz_data.get("status") != "completed":
                st.subheader(f"{quiz_data['topic_title']} — {quiz_data['difficulty']} Quiz")
                with st.form("quiz_submit_form"):
                    ans_map = {}
                    for idx, q in enumerate(quiz_data["questions"], start=1):
                        st.markdown(f"**Q{idx}. {q['question_text']}**")
                        choice = st.radio(
                            f"Select answer for Q{idx}",
                            ["A", "B", "C", "D"],
                            format_func=lambda opt, qq=q: f"{opt}) {qq['option_' + opt.lower()]}",
                            key=f"quiz_q_{q['id']}",
                            label_visibility="collapsed",
                        )
                        ans_map[str(q["id"])] = choice
                        st.divider()
                    submit_q = st.form_submit_button("Submit Assessment", type="primary")
                if submit_q:
                    res, _, msg = submit_assessment_attempt(quiz_data["id"], user["id"], ans_map, 120)
                    st.session_state.active_quiz_attempt_id = None
                    st.session_state.last_quiz_result_id = quiz_data["id"]
                    _sync_user_state(user["id"])
                    st.success(msg)
                    st.rerun()
                return

        if st.session_state.last_quiz_result_id:
            res = get_attempt_result(st.session_state.last_quiz_result_id, user["id"])
            if res:
                st.success(f"Last Result: **{res['topic_title']} ({res['difficulty']})** — **{res['score_percentage']}%** ({res['proficiency_level']})")

        c1, c2 = st.columns([2, 1])
        with c1:
            topic_map = {t["title"]: t["id"] for t in topics}
            sel_topic = st.selectbox("Choose Branch Topic", list(topic_map.keys()))
        with c2:
            sel_diff = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])

        if st.button("Start Timed Technical Quiz", type="primary"):
            aid, err = start_assessment_attempt(user["id"], topic_map[sel_topic], sel_diff)
            if aid:
                st.session_state.active_quiz_attempt_id = aid
                st.rerun()
            else:
                st.error(err)

        hist = get_user_assessment_history(user["id"], limit=15)
        if hist:
            st.subheader("Assessment History")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Topic": h["topic_title"],
                            "Difficulty": h["difficulty"],
                            "Score %": h["score_percentage"],
                            "Proficiency": h["proficiency_level"],
                            "Date": h["completed_at"],
                        }
                        for h in hist
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )

    elif page == "Skill Gap Analysis":
        st.header("📊 Explainable Skill Gap Analysis")
        roles = get_all_job_roles()
        role_map = {r["title"]: r["id"] for r in roles}
        default_title = latest_analysis["role_title"] if latest_analysis and latest_analysis["role_title"] in role_map else list(role_map.keys())[0]
        chosen_title = st.selectbox("Target Engineering Role", list(role_map.keys()), index=list(role_map.keys()).index(default_title))

        if st.button("Run Skill Gap Analysis", type="primary"):
            role = get_job_role_by_id(role_map[chosen_title])
            latest_res = get_latest_resume(user["id"])
            result = analyze_skill_gap(skills, role)
            recs = build_course_recommendations(result)
            roadmap = build_learning_roadmap(result, role)
            save_analysis(user["id"], latest_res["id"] if latest_res else None, role["id"], result, recs, roadmap)
            sync_student_learning_roadmap(user["id"])
            st.success(f"Completed analysis for {chosen_title}!")
            st.rerun()

        if latest_analysis:
            st.info(f"**{latest_analysis['role_title']}** — {latest_analysis['explanation']}")
            m1, m2, m3 = st.columns(3)
            with m1:
                st.success(f"Matched ({latest_analysis['matched_count']})")
                for sk in latest_analysis["matched_skills"]:
                    prov = sk.get("provenance") or "Exact Match"
                    st.markdown(f"- **{sk.get('skill_name', '')}** ({sk.get('tier', '')}) — {prov}")
            with m2:
                st.warning(f"Partial ({latest_analysis['partial_count']})")
                for sk in latest_analysis["partial_skills"]:
                    st.markdown(f"- **{sk.get('skill_name', '')}**: {sk.get('reason', 'Related skill')}")
            with m3:
                st.error(f"Missing ({latest_analysis['missing_count']})")
                for sk in latest_analysis["missing_skills"]:
                    st.markdown(f"- **{sk.get('skill_name', '')}** ({sk.get('tier', '')})")

    elif page == "Learning Roadmap":
        st.header("🗺️ Personalised 3-Tier Learning Roadmap")
        rm = get_student_learning_roadmap(user["id"])
        st.progress(rm["progress_percentage"] / 100.0, text=f"Overall Progress: {rm['completed_topics']}/{rm['total_topics']} topics ({rm['progress_percentage']}%)")

        for lvl in VALID_DIFFICULTIES:
            lvl_data = rm["levels"].get(lvl, {"items": [], "completed": 0, "total": 0, "percentage": 0.0})
            st.subheader(f"{lvl} Level ({lvl_data['completed']}/{lvl_data['total']} — {lvl_data['percentage']}%)")
            for item in lvl_data["items"]:
                checked = st.checkbox(
                    f"**{item['topic_name']}** ({item['estimated_duration']}) — {item['source_tag']}",
                    value=bool(item["is_completed"]),
                    key=f"rm_chk_{item['id']}",
                )
                if checked != bool(item["is_completed"]):
                    toggle_student_learning_topic(item["id"], user["id"], checked)
                    st.rerun()
                st.caption(item["why_important"])

    elif page == "Project Picks":
        st.header("💡 Smart Engineering Project Recommendations")
        branches = get_all_branches()
        f1, f2, f3 = st.columns(3)
        with f1:
            b_opt = st.selectbox("Filter Branch", ["ALL"] + [b["code"] for b in branches])
        with f2:
            d_opt = st.selectbox("Filter Difficulty", ["ALL"] + list(VALID_DIFFICULTIES))
        with f3:
            q_opt = st.text_input("Search Keyword", placeholder="Python, Verilog, ANSYS...")

        rec_data = recommend_projects_for_student(
            user,
            branch_filter=None if b_opt == "ALL" else b_opt,
            difficulty_filter=None if d_opt == "ALL" else d_opt,
            search_query=q_opt,
        )
        for proj in rec_data["projects"]:
            with st.expander(f"{proj['title']} — [{proj['branch_short']} • {proj['difficulty']} • Score {proj['match_score']}]"):
                st.write(proj["short_description"])
                st.markdown("**Why Recommended:** " + "; ".join(proj["recommendation_reasons"]))
                st.markdown("**Required Skills:** " + ", ".join(proj["required_skills"]))
                st.markdown("**Skills Gained:** " + ", ".join(proj["gained_skills"]))
                st.markdown("**Tools:** " + ", ".join(proj["tools"]))
                st.markdown("**Implementation Steps:**")
                for idx, step in enumerate(proj["implementation_steps"], start=1):
                    st.markdown(f"{idx}. {step}")
                if proj["is_saved"]:
                    st.success("Already saved in My Projects")
                elif st.button("Save to My Projects", key=f"save_proj_{proj['id']}"):
                    ok, msg, _ = save_project_for_student(user["id"], proj["id"])
                    if ok:
                        st.success(msg)
                        st.rerun()

    elif page == "My Projects":
        st.header("📁 My Projects Tracker")
        tracker = get_student_projects_with_stats(user["id"])
        stats = tracker["stats"]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Saved", stats["total"])
        c2.metric("In Progress", stats["in_progress"])
        c3.metric("Completed", stats["completed"])
        c4.metric("Completion %", f"{stats['completion_percentage']}%")

        with st.expander("➕ Add Custom Project"):
            branches = get_all_branches()
            with st.form("add_custom_proj"):
                ct = st.text_input("Project Title *")
                cb = st.selectbox("Branch", [b["code"] for b in branches])
                cd = st.selectbox("Difficulty", list(VALID_DIFFICULTIES), index=1)
                cs = st.selectbox("Status", list(VALID_PROJECT_STATUSES))
                ctech = st.text_input("Technologies Used", placeholder="Python, SQLite, React...")
                cgit = st.text_input("GitHub URL", placeholder="https://github.com/username/repo")
                cnote = st.text_input("Notes")
                if st.form_submit_button("Add Project", type="primary"):
                    ok, msg, _ = add_custom_project_for_student(
                        user["id"], ct, cb, cd, technologies_used=ctech, status=cs, github_url=cgit, notes=cnote
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

        for p in tracker["projects"]:
            with st.container(border=True):
                st.subheader(f"{p['title']} ({p['status']})")
                st.caption(f"{p['branch_code']} • {p['difficulty']} • Tech: {p['technologies_used']}")
                u1, u2, u3 = st.columns([1, 2, 1])
                with u1:
                    new_st = st.selectbox("Status", list(VALID_PROJECT_STATUSES), index=list(VALID_PROJECT_STATUSES).index(p["status"]), key=f"st_{p['id']}")
                with u2:
                    new_git = st.text_input("GitHub URL", value=p["github_url"], key=f"git_{p['id']}")
                with u3:
                    st.write("")
                    if st.button("Update", key=f"upd_{p['id']}"):
                        ok, msg = update_student_project(p["id"], user["id"], new_st, p["notes"], new_git, p["technologies_used"])
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    if st.button("Delete", key=f"del_{p['id']}"):
                        delete_student_project(p["id"], user["id"])
                        st.rerun()

    elif page == "Learning Resources":
        st.header("📚 Engineering Learning Resources")
        branches = get_all_branches()
        res_all = get_learning_resources()
        r1, r2, r3 = st.columns(3)
        with r1:
            rb = st.selectbox("Branch", ["ALL"] + [b["code"] for b in branches])
        with r2:
            rd = st.selectbox("Difficulty", ["ALL"] + list(VALID_DIFFICULTIES))
        with r3:
            rt = st.selectbox("Type", ["ALL"] + res_all["resource_types"])

        filtered = get_learning_resources(
            branch_code=None if rb == "ALL" else rb,
            difficulty=None if rd == "ALL" else rd,
            resource_type=None if rt == "ALL" else rt,
        )
        for r in filtered["resources"]:
            badge = "Verified" if r["is_verified_url"] else "Unverified"
            st.markdown(f"- **[{r['title']}]({r['url']})** — {r['platform']} | `{r['skill_topic']}` | {r['difficulty']} | {r['resource_type']} | *{badge}*")


# ---------------------------------------------------------------------------
# HR Portal Views
# ---------------------------------------------------------------------------

def render_hr_portal() -> None:
    prof = st.session_state.get("hr_profile") or {"name": "HR Recruiter", "company": "Hiring Partner", "email": "hr@skillbridge.ai"}
    with st.sidebar:
        st.markdown(
            """
            <div class="sb-brand-badge">
              <div class="sb-brand-icon"><i class="bi bi-building-check"></i></div>
              <div>
                <div style="font-weight:800; font-size:1.05rem; line-height:1.1;">SkillBridge AI</div>
                <div style="font-size:0.72rem; color:#38bdf8;">Recruiter Portal</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption(f"**{prof.get('name')}**\n\n{prof.get('company')} • {prof.get('email')}")
        hr_page = st.radio(
            "HR Recruiter Menu",
            ["Dashboard", "Job Vacancies", "Resume Screening", "Shortlisted Candidates"],
        )
        st.divider()
        if st.button("🎓 Switch to Student Portal", use_container_width=True):
            st.session_state.auth_mode = None
            st.session_state.login_screen = "student"
            st.rerun()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.hr_logged_in = False
            st.session_state.hr_profile = {}
            st.session_state.auth_mode = None
            st.rerun()

    jobs = get_hr_demo_jobs(st.session_state)
    candidates = get_hr_candidates_with_status(st.session_state)
    screened = sum(1 for c in candidates if c["screened"])
    shortlisted = [c for c in candidates if c["is_shortlisted"]]

    if hr_page == "Dashboard":
        st.markdown(
            f"""
            <div class="sb-hero">
              <div style="font-size:0.85rem; opacity:0.85;">{prof.get('name')} • {prof.get('company')}</div>
              <h2 style="margin:0.2rem 0;">Welcome to SkillBridge AI HR Portal.</h2>
              <div style="font-size:0.95rem; opacity:0.9;">Manage engineering vacancies, candidate match profiles, and shortlisted talent.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Jobs", len(jobs))
        k2.metric("Total Candidates", len(candidates))
        k3.metric("Resumes Screened", screened)
        k4.metric("Shortlisted", len(shortlisted))

        df = pd.DataFrame(
            {
                "Metric": ["Total Jobs", "Total Candidates", "Resumes Screened", "Shortlisted"],
                "Count": [len(jobs), len(candidates), screened, len(shortlisted)],
            }
        ).set_index("Metric")
        st.bar_chart(df)

    elif hr_page == "Job Vacancies":
        st.header("💼 Engineering Job Vacancies")
        with st.expander("➕ Post a Job"):
            with st.form("hr_post_job"):
                jt = st.text_input("Job Title *")
                jc = st.text_input("Company", value=prof.get("company", "Hiring Partner"))
                js = st.text_input("Required Skills (comma-separated) *", placeholder="Python, SQL, Docker")
                jl = st.text_input("Location", value="Bengaluru, India (Hybrid)")
                je = st.text_input("Experience Level", value="0–2 Years (Entry Level)")
                jd = st.text_area("Description")
                if st.form_submit_button("Post Job", type="primary"):
                    if not jt.strip() or not js.strip():
                        st.warning("Job Title and Required Skills are required.")
                    else:
                        st.session_state.hr_custom_jobs.append(
                            {
                                "id": f"custom-{uuid.uuid4().hex[:6]}",
                                "title": jt.strip(),
                                "company": jc.strip() or "Hiring Partner",
                                "required_skills": [s.strip() for s in js.split(",") if s.strip()],
                                "experience_level": je.strip(),
                                "location": jl.strip(),
                                "description": jd.strip() or f"Open role for {jt.strip()}.",
                                "is_custom": True,
                            }
                        )
                        st.success(f"Posted '{jt.strip()}'!")
                        st.rerun()

        cols = st.columns(2)
        for idx, job in enumerate(jobs):
            with cols[idx % 2]:
                with st.container(border=True):
                    st.subheader(job["title"])
                    st.caption(f"{job['company']} • {job['experience_level']} • {job['location']}")
                    st.write(job["description"])
                    st.markdown("**Required Skills:** " + ", ".join(job["required_skills"]))

    elif hr_page == "Resume Screening":
        st.header("🧾 Resume Screening & Candidate Matching")
        job_titles = ["ALL"] + [j["title"] for j in jobs]
        sel_job = st.selectbox("Filter by Applied Job", job_titles)
        filtered_cands = get_hr_candidates_with_status(st.session_state, job_filter=sel_job)

        for c in filtered_cands:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 1, 1])
                with c1:
                    st.markdown(f"**{c['name']}** — *{c['job_applied']}*")
                    st.caption(f"{c['branch']} • {c['college']}")
                    st.markdown("**Skills:** " + ", ".join(c["skills"]))
                with c2:
                    st.metric("Skill Match", f"{c['match_score']}%")
                with c3:
                    st.write("")
                    if c["is_shortlisted"]:
                        if st.button("Remove", key=f"hr_rem_{c['id']}"):
                            ids = list(get_hr_shortlisted_ids(st.session_state))
                            if c["id"] in ids:
                                ids.remove(c["id"])
                            st.session_state["hr_shortlisted_ids"] = ids
                            st.rerun()
                    else:
                        if st.button("Shortlist", type="primary", key=f"hr_add_{c['id']}"):
                            ids = list(get_hr_shortlisted_ids(st.session_state))
                            if c["id"] not in ids:
                                ids.append(c["id"])
                            st.session_state["hr_shortlisted_ids"] = ids
                            st.rerun()

    elif hr_page == "Shortlisted Candidates":
        st.header(f"⭐ Shortlisted Candidates ({len(shortlisted)})")
        if not shortlisted:
            st.info("No candidates currently shortlisted. Visit Resume Screening to add candidates.")
        for c in shortlisted:
            with st.container(border=True):
                c1, c2, c3 = st.columns([3, 1, 1])
                with c1:
                    st.markdown(f"**{c['name']}** — {c['job_applied']}")
                    st.caption(f"{c['branch']} • {', '.join(c['skills'])}")
                with c2:
                    st.metric("Match", f"{c['match_score']}%")
                with c3:
                    st.write("")
                    if st.button("Remove from Shortlist", key=f"short_rem_{c['id']}"):
                        ids = list(get_hr_shortlisted_ids(st.session_state))
                        if c["id"] in ids:
                            ids.remove(c["id"])
                        st.session_state["hr_shortlisted_ids"] = ids
                        st.rerun()


# ---------------------------------------------------------------------------
# App Router
# ---------------------------------------------------------------------------

if st.session_state.auth_mode == "student":
    render_student_portal()
elif st.session_state.auth_mode == "hr" and st.session_state.hr_logged_in:
    render_hr_portal()
else:
    render_login_gateway()
