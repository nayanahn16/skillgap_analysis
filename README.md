# SkillBridge AI — AI-Powered Skill Gap Analysis Platform

An end-to-end, explainable **Skill Gap Analysis Platform** built for engineering students and fresh graduates. Students can upload a **PDF or DOCX resume** (or enter skills manually), extract technical and soft skills using **spaCy & NLTK NLP**, compare their profile against **8 curated target engineering job roles**, view color-coded skill gaps, access verified course recommendations, and track progress along a **3-stage personalized learning roadmap**.

---

## Key Features

1. **User Dashboard (`/dashboard`)**:
   - Personalized student profile welcome banner (with profile switching and creation).
   - KPI summary cards: Total Skills Identified, Matched Skills, Missing Skills, Overall Job Readiness %.
   - Doughnut and tier-breakdown bar charts (Chart.js), roadmap progress bar, top course recommendations, and recent analysis history.

2. **Resume Upload & NLP Skill Extraction (`/upload`)**:
   - Supports `.pdf` (via `pdfplumber` with `PyPDF2` fallback) and `.docx` (via `python-docx`).
   - Also supports pasting resume text or loading built-in sample resumes for quick demonstrations.
   - Extracts programming languages, frameworks, data/AI tools, databases, core CS subjects, DevOps tools, and soft skills using **spaCy `PhraseMatcher`** + **NLTK tokenization & lemmatization** + alias normalization.
   - Interactive skill chips allowing students to **manually add or remove skills**.

3. **Target Job Role Selection (`/roles`)**:
   - Curated local database covering **8 engineering roles**:
     1. Data Scientist
     2. Data Analyst
     3. AI/ML Engineer
     4. Python Developer
     5. Java Developer
     6. Web Developer
     7. Software Engineer
     8. Full Stack Developer
   - Required skills categorized into **Essential**, **Intermediate**, and **Advanced** tiers.

4. **Explainable Skill Gap Analysis (`/analysis`)**:
   - **Green**: Exact matching skills (`1.0` credit).
   - **Yellow**: Partially matching skills (`0.5` credit) identified via curated skill-relation mappings and **Scikit-learn TF-IDF cosine similarity**, with a plain-English reason for every partial match.
   - **Red**: Missing skills (`0.0` credit).
   - **Transparent Coverage Formula**:
     $$\text{Skill Coverage (\%)} = \frac{\text{Matched} + 0.5 \times \text{Partial}}{\text{Total Required}} \times 100$$

5. **Personalised Course Recommendations (`/recommendations`)**:
   - Maps every missing and partial skill to curated courses across **Coursera, freeCodeCamp, NPTEL, YouTube, and Udemy**.
   - Displays skill name, gap status, priority level (**High / Medium / Low**), platform, duration, and clickable course link, with interactive filtering.

6. **3-Stage Learning Roadmap (`/roadmap`)**:
   - **Stage 1: Beginner** (fundamentals and missing Essential skills)
   - **Stage 2: Intermediate** (hands-on exercises, partial-skill upgrades, and mini-projects)
   - **Stage 3: Advanced** (real-world capstone projects, Advanced skills, and technical interview preparation)
   - Interactive completion checkboxes persisted in SQLite.

7. **Job Readiness & Progress Tracking (`/progress`)**:
   - Categorizes readiness transparently:
     - `0–30%`: **Beginner**
     - `31–60%`: **Developing**
     - `61–80%`: **Intermediate**
     - `81–100%`: **Job Ready**
   - Includes clear disclaimer that coverage is an estimated skill readiness indicator, not a guarantee of employment.

---

## Project Structure

```text
skill gap analysis/
├── app.py                      # Flask server, routes, and interactive JSON APIs
├── requirements.txt            # Python dependencies
├── README.md                   # Project documentation and setup guide
├── database/
│   └── skill_gap.db            # SQLite database (auto-created & seeded on startup)
├── modules/
│   ├── __init__.py
│   ├── database.py             # SQLite schema & CRUD operations
│   ├── resume_parser.py        # PDF (pdfplumber / PyPDF2) and DOCX text extraction
│   ├── nlp_extractor.py        # spaCy + NLTK NLP skill extraction & normalization
│   ├── skill_matcher.py        # Explainable gap analysis & TF-IDF similarity matcher
│   ├── recommender.py          # Course recommendations & 3-stage roadmap builder
│   └── seed_data.py            # Curated 8 roles, skill taxonomy, courses & demo profiles
├── static/
│   ├── css/style.css           # Modern dark-navy/light-blue/purple SaaS UI styles
│   ├── js/app.js               # Drag-and-drop upload, roadmap toggles, filters
│   └── images/hero-illustration.svg
├── templates/
│   ├── base.html
│   ├── index.html              # Home / Landing Page
│   ├── dashboard.html          # User Dashboard
│   ├── upload.html             # Resume Upload & Skill Extraction
│   ├── roles.html              # Target Job Role Selection
│   ├── analysis.html           # Skill Gap Analysis Results
│   ├── recommendations.html    # Course Recommendations
│   ├── roadmap.html            # 3-Stage Learning Roadmap
│   └── progress.html           # Progress Tracking & Job Readiness Dashboard
└── uploads/
    ├── sample_resume_datascience.pdf
    └── sample_resume_fullstack.docx
```

---

## Local Setup & Installation

1. **Create and activate a virtual environment (recommended)**:
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # macOS/Linux:
   source venv/bin/activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Download spaCy model & NLTK corpora**:
   ```bash
   python -m spacy download en_core_web_sm
   python -c "import nltk; [nltk.download(p) for p in ('punkt', 'punkt_tab', 'stopwords', 'wordnet')]"
   ```

4. **Run the Flask application**:
   ```bash
   python app.py
   ```

5. Open your browser at **http://127.0.0.1:5000**

---

## College Presentation / Demo Walkthrough

- Two realistic engineering student profiles (**Aarav Sharma** and **Priya Nair**) are pre-seeded in SQLite so the dashboard, charts, history, and roadmap work immediately on first launch.
- Sample downloadable files (`uploads/sample_resume_datascience.pdf` and `uploads/sample_resume_fullstack.docx`) are included so you can demonstrate live PDF/DOCX uploading and NLP extraction during your viva.
- Switch profiles or create a fresh student profile anytime from the top-right dropdown or sidebar.
