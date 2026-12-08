"""Illustrative demo data and session helpers for SkillBridge AI HR Portal (Expo Prototype)."""

from __future__ import annotations

DEMO_HR_EMAIL = "hr@skillbridge.ai"
DEMO_HR_PASSWORD = "hr123"

DEMO_HR_JOBS = [
    {
        "id": "job-python",
        "title": "Python Developer",
        "company": "SkillBridge Tech Labs",
        "required_skills": ["Python", "SQL", "Django", "Git"],
        "experience_level": "0–2 Years (Entry Level)",
        "location": "Bengaluru, India (Hybrid)",
        "description": "Build backend REST APIs, database models, and automation services using Python, Django, and SQL.",
        "is_custom": False,
    },
    {
        "id": "job-ds",
        "title": "Data Scientist",
        "company": "Apex Analytics AI",
        "required_skills": ["Python", "Machine Learning", "SQL", "Statistics"],
        "experience_level": "0–2 Years (Junior)",
        "location": "Hyderabad, India (On-site)",
        "description": "Analyze structured datasets, validate statistical hypotheses, and train predictive ML models.",
        "is_custom": False,
    },
    {
        "id": "job-java",
        "title": "Java Developer",
        "company": "FinCore Systems",
        "required_skills": ["Java", "DSA", "OOP", "SQL"],
        "experience_level": "Fresher / 0–1 Year",
        "location": "Pune, India (Hybrid)",
        "description": "Design modular object-oriented backend services with clean data structures and relational persistence.",
        "is_custom": False,
    },
    {
        "id": "job-web",
        "title": "Web Developer",
        "company": "BrightSpark Digital",
        "required_skills": ["HTML", "CSS", "JavaScript", "React"],
        "experience_level": "0–2 Years (Entry Level)",
        "location": "Remote / Bengaluru",
        "description": "Craft responsive web interfaces, reusable React components, and accessible user workflows.",
        "is_custom": False,
    },
]

# 12 illustrative demo candidates (10 screened, 5 initially shortlisted)
DEMO_HR_CANDIDATES = [
    {
        "id": 101,
        "name": "Ananya Deshmukh",
        "branch": "Computer Science Engineering (CSE)",
        "semester": "8th Sem",
        "college": "RV College of Engineering",
        "skills": ["Python", "SQL", "Django", "Git", "Flask"],
        "job_applied": "Python Developer",
        "match_score": 92,
        "screened": True,
        "default_shortlisted": True,
        "summary": "Final-year CSE student with two Django + PostgreSQL projects and strong Git workflow experience.",
    },
    {
        "id": 102,
        "name": "Rohan Kulkarni",
        "branch": "Artificial Intelligence & Data Science (AI & DS)",
        "semester": "8th Sem",
        "college": "BMS College of Engineering",
        "skills": ["Python", "Machine Learning", "SQL", "Statistics", "Pandas"],
        "job_applied": "Data Scientist",
        "match_score": 85,
        "screened": True,
        "default_shortlisted": True,
        "summary": "Built customer churn prediction and statistical A/B evaluation notebooks using Scikit-learn and SQL.",
    },
    {
        "id": 103,
        "name": "Meera Nair",
        "branch": "Information Science Engineering (ISE)",
        "semester": "7th Sem",
        "college": "PES University",
        "skills": ["Java", "DSA", "OOP", "SQL", "Spring Boot"],
        "job_applied": "Java Developer",
        "match_score": 88,
        "screened": True,
        "default_shortlisted": True,
        "summary": "Solved 250+ DSA problems in Java and developed a campus inventory microservice with OOP principles.",
    },
    {
        "id": 104,
        "name": "Karthik Reddy",
        "branch": "Computer Science Engineering (CSE)",
        "semester": "8th Sem",
        "college": "MS Ramaiah Institute of Technology",
        "skills": ["HTML", "CSS", "JavaScript", "React", "Bootstrap"],
        "job_applied": "Web Developer",
        "match_score": 90,
        "screened": True,
        "default_shortlisted": True,
        "summary": "Created responsive React dashboards with clean component state and mobile-first Bootstrap layouts.",
    },
    {
        "id": 105,
        "name": "Sneha Patil",
        "branch": "Information Science Engineering (ISE)",
        "semester": "7th Sem",
        "college": "Dayananda Sagar College of Engineering",
        "skills": ["Python", "SQL", "Git", "REST APIs"],
        "job_applied": "Python Developer",
        "match_score": 76,
        "screened": True,
        "default_shortlisted": False,
        "summary": "Solid Python and SQL fundamentals; currently expanding hands-on Django ORM experience.",
    },
    {
        "id": 106,
        "name": "Vikram Joshi",
        "branch": "Electronics & Communication (ECE)",
        "semester": "8th Sem",
        "college": "NITK Surathkal",
        "skills": ["Python", "Statistics", "SQL", "NumPy"],
        "job_applied": "Data Scientist",
        "match_score": 64,
        "screened": True,
        "default_shortlisted": False,
        "summary": "Strong quantitative background transitioning from signal processing into applied data science.",
    },
    {
        "id": 107,
        "name": "Divya Menon",
        "branch": "Computer Science Engineering (CSE)",
        "semester": "8th Sem",
        "college": "VIT Vellore",
        "skills": ["HTML", "CSS", "JavaScript", "React", "Git"],
        "job_applied": "Web Developer",
        "match_score": 84,
        "screened": True,
        "default_shortlisted": True,
        "summary": "Designed interactive student portals in React and collaborated via GitHub pull requests.",
    },
    {
        "id": 108,
        "name": "Aditya Verma",
        "branch": "Computer Science Engineering (CSE)",
        "semester": "7th Sem",
        "college": "Manipal Institute of Technology",
        "skills": ["Java", "OOP", "SQL", "Git"],
        "job_applied": "Java Developer",
        "match_score": 74,
        "screened": True,
        "default_shortlisted": False,
        "summary": "Comfortable with Java OOP and relational databases; practicing graph & DP interview topics.",
    },
    {
        "id": 109,
        "name": "Priyanka Shetty",
        "branch": "Artificial Intelligence & Data Science (AI & DS)",
        "semester": "6th Sem",
        "college": "NMAM Institute of Technology",
        "skills": ["Python", "Machine Learning", "Statistics", "Data Visualization"],
        "job_applied": "Data Scientist",
        "match_score": 79,
        "screened": True,
        "default_shortlisted": False,
        "summary": "Completed regression and classification capstones; strengthening advanced SQL window queries.",
    },
    {
        "id": 110,
        "name": "Siddharth Rao",
        "branch": "Electrical & Electronics (EEE)",
        "semester": "8th Sem",
        "college": "BMS Institute of Technology",
        "skills": ["Python", "Git", "SQL"],
        "job_applied": "Python Developer",
        "match_score": 68,
        "screened": True,
        "default_shortlisted": False,
        "summary": "Automated lab data logging in Python and SQLite; learning Django web fundamentals.",
    },
    {
        "id": 111,
        "name": "Neha Iyer",
        "branch": "Information Science Engineering (ISE)",
        "semester": "6th Sem",
        "college": "SJCE Mysuru",
        "skills": ["HTML", "CSS", "JavaScript"],
        "job_applied": "Web Developer",
        "match_score": 62,
        "screened": False,
        "default_shortlisted": False,
        "summary": "Strong static frontend fundamentals; currently building first React SPA.",
    },
    {
        "id": 112,
        "name": "Arjun Malhotra",
        "branch": "Mechanical Engineering",
        "semester": "8th Sem",
        "college": "NIT Calicut",
        "skills": ["Java", "OOP", "C++"],
        "job_applied": "Java Developer",
        "match_score": 58,
        "screened": False,
        "default_shortlisted": False,
        "summary": "Cross-disciplinary engineering candidate with solid OOP coding practice.",
    },
]


def get_hr_demo_jobs(session_obj: dict) -> list[dict]:
    """Return initial 4 demo jobs plus any jobs added during the current demo session."""
    custom_jobs = session_obj.get("hr_custom_jobs") or []
    return list(DEMO_HR_JOBS) + list(custom_jobs)


def get_hr_shortlisted_ids(session_obj: dict) -> list[int]:
    """Return shortlisted candidate IDs for the current session (initialized with 5 illustrative defaults)."""
    if "hr_shortlisted_ids" not in session_obj:
        session_obj["hr_shortlisted_ids"] = [
            c["id"] for c in DEMO_HR_CANDIDATES if c["default_shortlisted"]
        ]
    return list(session_obj["hr_shortlisted_ids"])


def get_hr_candidates_with_status(session_obj: dict, job_filter: str = "") -> list[dict]:
    """Return illustrative candidates annotated with live session shortlist status."""
    shortlisted = set(get_hr_shortlisted_ids(session_obj))
    q = (job_filter or "").strip().lower()
    results = []
    for c in DEMO_HR_CANDIDATES:
        if q and q != "all" and c["job_applied"].lower() != q:
            continue
        item = dict(c)
        item["is_shortlisted"] = c["id"] in shortlisted
        results.append(item)
    return results
