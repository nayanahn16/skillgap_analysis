"""Curated local knowledge base: skill taxonomy, 8 job roles, courses, and demo profiles."""

from modules.branch_data import (
    BRANCH_CAREER_PATHS,
    BRANCH_COURSES,
    BRANCH_EXTRA_SKILLS,
    BRANCH_JOB_ROLES,
    BRANCH_SKILLS,
    ENGINEERING_BRANCHES,
)
from modules.project_catalog_data import (
    LEARNING_RESOURCES,
    PROJECTS_CATALOG,
)
from modules.database import (
    add_user_skill,
    create_user,
    get_connection,
    now_iso,
)

# Canonical skill taxonomy with categories and aliases for NLP normalization
SKILL_CATALOG = [
    # Programming Languages
    {"name": "Python", "category": "Programming Languages", "aliases": ["python", "python3", "python 3"]},
    {"name": "Java", "category": "Programming Languages", "aliases": ["java", "core java", "java 8", "java 11", "java 17", "jdk"]},
    {"name": "JavaScript", "category": "Programming Languages", "aliases": ["javascript", "js", "es6", "ecmascript"]},
    {"name": "TypeScript", "category": "Programming Languages", "aliases": ["typescript", "type script"]},
    {"name": "C++", "category": "Programming Languages", "aliases": ["c++", "cpp"]},
    {"name": "C", "category": "Programming Languages", "aliases": ["c programming", "ansi c", "c language"]},
    {"name": "SQL", "category": "Databases & Querying", "aliases": ["sql", "structured query language", "tsql", "t-sql", "pl/sql"]},
    {"name": "HTML", "category": "Web & Frontend", "aliases": ["html", "html5"]},
    {"name": "CSS", "category": "Web & Frontend", "aliases": ["css", "css3", "flexbox", "css grid"]},

    # Data Science & AI/ML
    {"name": "Statistics", "category": "Data & AI", "aliases": ["statistics", "statistical analysis", "probability and statistics", "hypothesis testing", "inferential statistics"]},
    {"name": "Pandas", "category": "Data & AI", "aliases": ["pandas"]},
    {"name": "NumPy", "category": "Data & AI", "aliases": ["numpy", "numerical python"]},
    {"name": "Data Visualization", "category": "Data & AI", "aliases": ["data visualization", "data visualisation", "visual analytics"]},
    {"name": "Matplotlib", "category": "Data & AI", "aliases": ["matplotlib", "pyplot"]},
    {"name": "Seaborn", "category": "Data & AI", "aliases": ["seaborn"]},
    {"name": "Tableau", "category": "Data & AI", "aliases": ["tableau", "tableau desktop"]},
    {"name": "Power BI", "category": "Data & AI", "aliases": ["power bi", "powerbi", "power-bi", "dax"]},
    {"name": "Excel", "category": "Data & AI", "aliases": ["excel", "microsoft excel", "ms excel", "pivot tables", "vlookup"]},
    {"name": "Data Cleaning", "category": "Data & AI", "aliases": ["data cleaning", "data wrangling", "data preprocessing", "exploratory data analysis"]},
    {"name": "Machine Learning", "category": "Data & AI", "aliases": ["machine learning", "supervised learning", "unsupervised learning"]},
    {"name": "Scikit-learn", "category": "Data & AI", "aliases": ["scikit-learn", "sklearn", "scikit learn"]},
    {"name": "Deep Learning", "category": "Data & AI", "aliases": ["deep learning", "neural networks", "convolutional neural network", "recurrent neural network"]},
    {"name": "TensorFlow", "category": "Data & AI", "aliases": ["tensorflow", "keras"]},
    {"name": "PyTorch", "category": "Data & AI", "aliases": ["pytorch"]},
    {"name": "Natural Language Processing", "category": "Data & AI", "aliases": ["natural language processing", "spacy", "nltk", "text mining", "large language models"]},
    {"name": "Feature Engineering", "category": "Data & AI", "aliases": ["feature engineering", "feature selection"]},
    {"name": "MLOps", "category": "Data & AI", "aliases": ["mlops", "model deployment", "mlflow", "model serving"]},
    {"name": "Computer Vision", "category": "Data & AI", "aliases": ["computer vision", "opencv", "image processing"]},

    # Web & Frontend
    {"name": "React", "category": "Web & Frontend", "aliases": ["react", "reactjs", "react.js", "react hooks"]},
    {"name": "Angular", "category": "Web & Frontend", "aliases": ["angular", "angularjs"]},
    {"name": "Vue.js", "category": "Web & Frontend", "aliases": ["vue.js", "vuejs"]},
    {"name": "Bootstrap", "category": "Web & Frontend", "aliases": ["bootstrap", "bootstrap 5", "bootstrap 4"]},
    {"name": "Tailwind CSS", "category": "Web & Frontend", "aliases": ["tailwind", "tailwind css", "tailwindcss"]},
    {"name": "Responsive Design", "category": "Web & Frontend", "aliases": ["responsive design", "responsive web design", "mobile first design"]},
    {"name": "Web Accessibility", "category": "Web & Frontend", "aliases": ["web accessibility", "a11y", "wcag"]},
    {"name": "State Management", "category": "Web & Frontend", "aliases": ["state management", "redux", "context api", "zustand"]},

    # Backend & Frameworks
    {"name": "Flask", "category": "Backend & APIs", "aliases": ["flask", "flask api"]},
    {"name": "Django", "category": "Backend & APIs", "aliases": ["django", "django rest framework", "drf"]},
    {"name": "FastAPI", "category": "Backend & APIs", "aliases": ["fastapi", "fast api"]},
    {"name": "Node.js", "category": "Backend & APIs", "aliases": ["node.js", "nodejs", "node js"]},
    {"name": "Express.js", "category": "Backend & APIs", "aliases": ["express.js", "expressjs", "express js"]},
    {"name": "Spring Boot", "category": "Backend & APIs", "aliases": ["spring boot", "springboot", "spring-boot", "spring framework", "spring mvc"]},
    {"name": "Hibernate", "category": "Backend & APIs", "aliases": ["hibernate", "jpa", "spring data jpa"]},
    {"name": "REST APIs", "category": "Backend & APIs", "aliases": ["rest api", "rest apis", "restful", "restful api", "restful apis", "restful web services"]},
    {"name": "Authentication & Security", "category": "Backend & APIs", "aliases": ["jwt", "oauth", "oauth2", "spring security", "web security", "user authentication"]},
    {"name": "Microservices", "category": "Backend & APIs", "aliases": ["microservices", "distributed systems", "microservice architecture"]},

    # Databases
    {"name": "MySQL", "category": "Databases & Querying", "aliases": ["mysql"]},
    {"name": "PostgreSQL", "category": "Databases & Querying", "aliases": ["postgresql", "postgres"]},
    {"name": "SQLite", "category": "Databases & Querying", "aliases": ["sqlite", "sqlite3"]},
    {"name": "MongoDB", "category": "Databases & Querying", "aliases": ["mongodb", "mongo", "nosql"]},

    # Core CS, Tools & DevOps
    {"name": "Data Structures & Algorithms", "category": "Core CS", "aliases": ["data structures", "algorithms", "data structures and algorithms", "data structures & algorithms", "dsa"]},
    {"name": "Object-Oriented Programming", "category": "Core CS", "aliases": ["object-oriented programming", "object oriented programming", "oop", "oops"]},
    {"name": "System Design", "category": "Core CS", "aliases": ["system design", "software architecture", "low level design", "high level design"]},
    {"name": "Operating Systems", "category": "Core CS", "aliases": ["operating systems", "linux", "unix", "shell scripting"]},
    {"name": "Git", "category": "Tools & DevOps", "aliases": ["git", "github", "gitlab", "version control"]},
    {"name": "Docker", "category": "Tools & DevOps", "aliases": ["docker", "containerization", "docker containers"]},
    {"name": "Kubernetes", "category": "Tools & DevOps", "aliases": ["kubernetes", "k8s"]},
    {"name": "CI/CD", "category": "Tools & DevOps", "aliases": ["ci/cd", "cicd", "github actions", "jenkins", "continuous integration"]},
    {"name": "Cloud Computing", "category": "Tools & DevOps", "aliases": ["cloud computing", "aws", "amazon web services", "microsoft azure", "azure", "google cloud", "gcp"]},
    {"name": "Unit Testing", "category": "Tools & DevOps", "aliases": ["unit testing", "pytest", "junit", "jest", "automated testing", "test driven development"]},
    {"name": "Maven & Gradle", "category": "Tools & DevOps", "aliases": ["maven", "gradle", "maven & gradle"]},

    # Soft Skills
    {"name": "Communication", "category": "Soft Skills", "aliases": ["communication", "communication skills", "technical writing", "presentation skills"]},
    {"name": "Problem Solving", "category": "Soft Skills", "aliases": ["problem solving", "problem-solving", "analytical thinking", "critical thinking"]},
    {"name": "Teamwork", "category": "Soft Skills", "aliases": ["teamwork", "team collaboration", "agile methodology", "scrum"]},
] + BRANCH_EXTRA_SKILLS

# Strictly evidence-based partial-match relationships with domain explanations.
# A skill is ONLY marked Partial when the user has a genuinely transferable prerequisite/sibling skill listed here.
RELATED_SKILL_MAP = {
    "SQL": {
        "MySQL": "MySQL uses standard relational SQL syntax (joins, aggregations, schemas).",
        "PostgreSQL": "PostgreSQL uses standard ANSI SQL and relational querying.",
        "SQLite": "SQLite uses standard relational SQL queries and schemas.",
    },
    "MySQL": {
        "SQL": "Core SQL querying transfers directly to MySQL.",
        "PostgreSQL": "PostgreSQL relational experience transfers closely to MySQL.",
        "SQLite": "SQLite relational skills transfer to MySQL.",
    },
    "PostgreSQL": {
        "SQL": "Core SQL knowledge transfers to PostgreSQL (add Postgres-specific indexing/JSONB).",
        "MySQL": "MySQL relational DB experience transfers directly to PostgreSQL.",
        "SQLite": "SQLite relational DB experience provides foundational SQL transferability.",
    },
    "Data Visualization": {
        "Matplotlib": "Matplotlib plotting experience covers Python chart construction.",
        "Seaborn": "Seaborn statistical plotting directly supports data visualization.",
        "Tableau": "Tableau dashboarding experience covers visual analytics principles.",
        "Power BI": "Power BI reporting covers dashboarding and visual storytelling.",
    },
    "Power BI": {
        "Tableau": "Tableau BI experience transfers to Power BI dashboarding concepts.",
        "Data Visualization": "General visualization skills support Power BI chart design.",
        "Excel": "Excel pivot tables and formulas share DAX/Power Query foundations.",
    },
    "Tableau": {
        "Power BI": "Power BI dashboarding transfers to Tableau visual analytics.",
        "Data Visualization": "Visualization principles transfer directly to Tableau.",
    },
    "Machine Learning": {
        "Scikit-learn": "Hands-on Scikit-learn experience covers applied classical ML workflows.",
        "Deep Learning": "Deep Learning concepts overlap with supervised ML fundamentals.",
        "Statistics": "Statistical modeling provides theoretical foundation for ML.",
    },
    "Scikit-learn": {
        "Machine Learning": "ML theory transfers directly to Scikit-learn APIs.",
        "Pandas": "Pandas DataFrames form the input pipeline for Scikit-learn models.",
        "NumPy": "NumPy arrays underpin Scikit-learn numerical computations.",
    },
    "Deep Learning": {
        "TensorFlow": "TensorFlow experience directly involves building neural networks.",
        "PyTorch": "PyTorch experience directly involves training deep neural networks.",
        "Machine Learning": "Classical ML training/validation concepts transfer to Deep Learning.",
    },
    "TensorFlow": {
        "PyTorch": "PyTorch tensor/autograd workflows transfer quickly to TensorFlow/Keras.",
        "Deep Learning": "Deep learning theory transfers directly to TensorFlow.",
    },
    "PyTorch": {
        "TensorFlow": "TensorFlow neural network workflows transfer quickly to PyTorch.",
        "Deep Learning": "Deep learning theory transfers directly to PyTorch.",
    },
    "Natural Language Processing": {
        "Machine Learning": "Supervised ML classification/clustering applies directly to text pipelines.",
        "Deep Learning": "Neural sequence/transformer models power modern NLP.",
    },
    "React": {
        "JavaScript": "Strong JavaScript (ES6+) provides the core foundation for React components.",
        "TypeScript": "TypeScript experience transfers cleanly to typed React development.",
        "Angular": "Component-based SPA architecture in Angular transfers to React.",
        "Vue.js": "Component-driven frontend patterns in Vue.js transfer to React.",
    },
    "TypeScript": {
        "JavaScript": "JavaScript is the runtime subset of TypeScript; only static typing is missing.",
    },
    "REST APIs": {
        "Flask": "Flask route handlers commonly implement RESTful JSON APIs.",
        "Django": "Django web/DRF experience overlaps with REST API design.",
        "FastAPI": "FastAPI is built specifically for modern REST APIs.",
        "Express.js": "Express.js routing implements RESTful HTTP endpoints.",
        "Spring Boot": "Spring Boot controllers expose RESTful Java APIs.",
    },
    "Flask": {
        "Django": "Django Python web architecture transfers easily to Flask.",
        "FastAPI": "FastAPI Python endpoint design transfers directly to Flask.",
        "REST APIs": "REST API concepts transfer to Flask routing.",
    },
    "Django": {
        "Flask": "Flask Python backend experience transfers to Django.",
        "FastAPI": "FastAPI Python web API experience transfers to Django.",
        "REST APIs": "REST API patterns transfer to Django REST Framework.",
    },
    "FastAPI": {
        "Flask": "Flask Python routing transfers smoothly to FastAPI.",
        "Django": "Django backend experience transfers to FastAPI.",
        "REST APIs": "RESTful API concepts transfer directly to FastAPI.",
    },
    "Node.js": {
        "Express.js": "Express.js runs on Node.js server runtime.",
        "JavaScript": "JavaScript fluency transfers directly to server-side Node.js.",
    },
    "Express.js": {
        "Node.js": "Node.js runtime experience is the direct prerequisite for Express.js.",
        "REST APIs": "REST API design transfers to Express middleware/routing.",
    },
    "Spring Boot": {
        "Java": "Core Java fluency is the primary prerequisite for Spring Boot.",
        "REST APIs": "REST API concepts transfer to Spring Boot controllers.",
        "Hibernate": "Hibernate/JPA integrates closely inside Spring Boot applications.",
    },
    "Hibernate": {
        "Spring Boot": "Spring Boot data layers commonly configure JPA/Hibernate.",
        "SQL": "Relational SQL modeling transfers directly to Hibernate ORM.",
    },
    "Docker": {
        "Kubernetes": "Kubernetes orchestrates Docker-compatible containers.",
        "Operating Systems": "Linux CLI and process isolation concepts support Docker.",
    },
    "Kubernetes": {
        "Docker": "Docker containerization is the prerequisite building block for Kubernetes.",
    },
    "CI/CD": {
        "Git": "Git repository workflows trigger CI/CD automation pipelines.",
        "Docker": "Docker images are standard deployment artifacts in CI/CD pipelines.",
    },
    "Cloud Computing": {
        "Docker": "Containerized apps are standard cloud deployment workloads.",
        "Operating Systems": "Linux administration skills transfer directly to cloud VMs.",
    },
    "System Design": {
        "Microservices": "Microservices architecture covers key distributed system design patterns.",
        "REST APIs": "API contract design is an essential building block of system design.",
    },
    "Microservices": {
        "REST APIs": "RESTful communication is a primary pattern between microservices.",
        "System Design": "Architectural scalability patterns transfer to microservices.",
        "Docker": "Containerization is standard for packaging microservices.",
    },
    "Responsive Design": {
        "CSS": "CSS Flexbox and Grid are the core tools for responsive design.",
        "Bootstrap": "Bootstrap grid utilities implement responsive breakpoints.",
        "Tailwind CSS": "Tailwind responsive utility prefixes implement mobile-first design.",
    },
    "Bootstrap": {
        "CSS": "CSS layout fundamentals transfer directly to Bootstrap.",
        "Responsive Design": "Responsive layout concepts transfer to Bootstrap grid.",
    },
    "Tailwind CSS": {
        "CSS": "CSS styling fundamentals transfer directly to Tailwind utilities.",
        "Responsive Design": "Responsive design patterns map directly to Tailwind breakpoints.",
    },
    "Authentication & Security": {
        "REST APIs": "API header/token patterns provide context for JWT/OAuth security.",
        "Spring Boot": "Spring Boot backend workflows integrate with Spring Security.",
        "Django": "Django includes built-in session/auth middleware concepts.",
    },
    "MLOps": {
        "Docker": "Containerizing ML inference services is a core MLOps practice.",
        "Machine Learning": "Model training/evaluation lifecycle precedes MLOps deployment.",
        "CI/CD": "CI/CD automation concepts transfer directly to ML pipelines.",
    },
    "Feature Engineering": {
        "Pandas": "Pandas transformations are used to engineer tabular features.",
        "Scikit-learn": "Scikit-learn pipelines include scaling, encoding, and selection.",
        "Data Cleaning": "Data preprocessing overlaps closely with feature preparation.",
    },
    "Data Cleaning": {
        "Pandas": "Pandas DataFrames provide standard data cleaning operations.",
        "Excel": "Spreadsheet filtering/cleanup introduces data hygiene workflows.",
    },
    "Pandas": {
        "Data Cleaning": "Data cleaning tasks commonly use tabular manipulation.",
        "NumPy": "NumPy arrays underpin Pandas Series and DataFrames.",
    },
    "Embedded C": {
        "C": "Core C pointers and memory layout transfer directly to Embedded C.",
    },
    "VLSI Design": {
        "Verilog": "Verilog RTL modeling is the primary design entry for digital VLSI.",
        "Digital Electronics": "Digital logic gates and FSMs are foundational for VLSI.",
    },
    "Verilog": {
        "Digital Electronics": "Digital circuit design concepts transfer directly to Verilog HDL.",
    },
    "Cybersecurity": {
        "Network Security": "Network protocols and firewall defense are core pillars of cybersecurity.",
        "Authentication & Security": "Application security and auth concepts transfer to cybersecurity.",
    },
    "Network Security": {
        "Cybersecurity": "Security fundamentals transfer directly to network defense.",
        "Operating Systems": "Linux networking and OS internals support network security.",
    },
    "STAAD.Pro": {
        "Structural Analysis": "Structural load and bending theory transfers directly to STAAD.Pro.",
        "AutoCAD": "CAD drafting familiarity eases structural geometry entry in STAAD.Pro.",
    },
    "ANSYS": {
        "SolidWorks": "3D CAD geometry modeling transfers directly into ANSYS FEA meshing.",
    },
    "SolidWorks": {
        "AutoCAD": "2D engineering drafting skills transfer to 3D parametric SolidWorks.",
    },
}


JOB_ROLES = [
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "category": "Data & AI",
        "description": "Builds predictive machine learning models, runs statistical experiments, and transforms complex datasets into actionable insights.",
        "avg_timeline_weeks": 16,
        "icon": "bi-graph-up-arrow",
        "skills": [
            ("Python", "Essential", "Programming Languages", 1.2, "Primary language for data science workflows and modeling."),
            ("SQL", "Essential", "Databases & Querying", 1.2, "Querying relational databases and preparing analytical datasets."),
            ("Statistics", "Essential", "Data & AI", 1.1, "Probability distributions, hypothesis testing, and A/B testing."),
            ("Pandas", "Essential", "Data & AI", 1.0, "Data manipulation, cleaning, and tabular transformations."),
            ("NumPy", "Essential", "Data & AI", 1.0, "Vectorized numerical computation and array operations."),
            ("Machine Learning", "Intermediate", "Data & AI", 1.3, "Supervised and unsupervised modeling concepts and evaluation."),
            ("Scikit-learn", "Intermediate", "Data & AI", 1.1, "Implementing classification, regression, clustering, and pipelines."),
            ("Data Visualization", "Intermediate", "Data & AI", 1.0, "Communicating insights with Matplotlib, Seaborn, or BI charts."),
            ("Feature Engineering", "Intermediate", "Data & AI", 1.0, "Encoding, scaling, and crafting informative model predictors."),
            ("Deep Learning", "Advanced", "Data & AI", 1.1, "Neural architectures for unstructured text, vision, or sequence tasks."),
            ("MLOps", "Advanced", "Data & AI", 1.0, "Packaging, tracking, and deploying ML models into production."),
            ("Communication", "Essential", "Soft Skills", 0.9, "Explaining model trade-offs and findings to stakeholders."),
        ],
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "category": "Analytics & BI",
        "description": "Analyzes business metrics, builds interactive dashboards, cleans operational data, and answers stakeholder questions with clarity.",
        "avg_timeline_weeks": 10,
        "icon": "bi-bar-chart-line",
        "skills": [
            ("SQL", "Essential", "Databases & Querying", 1.3, "Writing joins, aggregations, window functions, and CTEs."),
            ("Excel", "Essential", "Data & AI", 1.1, "Pivot tables, lookup formulas, and spreadsheet modeling."),
            ("Python", "Essential", "Programming Languages", 1.0, "Automating data cleaning and exploratory analysis."),
            ("Statistics", "Essential", "Data & AI", 1.1, "Descriptive statistics, correlation, and significance testing."),
            ("Data Cleaning", "Essential", "Data & AI", 1.1, "Handling missing values, outliers, and inconsistent formats."),
            ("Pandas", "Intermediate", "Data & AI", 1.0, "Reshaping, merging, and summarizing datasets in Python."),
            ("Data Visualization", "Intermediate", "Data & AI", 1.2, "Designing clear charts and storytelling visuals."),
            ("Power BI", "Intermediate", "Data & AI", 1.1, "Building interactive business dashboards and DAX measures."),
            ("Tableau", "Advanced", "Data & AI", 1.0, "Creating executive visual analytics workbooks."),
            ("Communication", "Essential", "Soft Skills", 1.0, "Presenting KPI trends and business recommendations."),
            ("Problem Solving", "Intermediate", "Soft Skills", 0.9, "Translating ambiguous business questions into data queries."),
        ],
    },
    {
        "slug": "ai-ml-engineer",
        "title": "AI/ML Engineer",
        "category": "Artificial Intelligence",
        "description": "Designs, trains, optimizes, and deploys production machine learning, deep learning, and NLP systems at scale.",
        "avg_timeline_weeks": 18,
        "icon": "bi-cpu",
        "skills": [
            ("Python", "Essential", "Programming Languages", 1.3, "Core language for ML pipelines, training, and inference APIs."),
            ("Data Structures & Algorithms", "Essential", "Core CS", 1.1, "Efficient algorithmic design for scalable ML services."),
            ("NumPy", "Essential", "Data & AI", 1.0, "Matrix operations and tensor foundations."),
            ("Machine Learning", "Essential", "Data & AI", 1.3, "Core algorithms, regularization, validation, and tuning."),
            ("Scikit-learn", "Intermediate", "Data & AI", 1.0, "Classical ML preprocessing and model evaluation workflows."),
            ("Deep Learning", "Intermediate", "Data & AI", 1.2, "Backpropagation, CNNs, RNNs, and Transformer architectures."),
            ("PyTorch", "Intermediate", "Data & AI", 1.2, "Building and training custom deep neural networks."),
            ("TensorFlow", "Intermediate", "Data & AI", 1.0, "End-to-end neural model training and export."),
            ("Natural Language Processing", "Advanced", "Data & AI", 1.1, "Tokenization, embeddings, spaCy/NLTK pipelines, and LLMs."),
            ("Docker", "Advanced", "Tools & DevOps", 1.1, "Containerizing inference microservices consistently."),
            ("MLOps", "Advanced", "Data & AI", 1.2, "Experiment tracking, CI/CD for models, and serving APIs."),
            ("Git", "Essential", "Tools & DevOps", 0.9, "Collaborative source and experiment versioning."),
        ],
    },
    {
        "slug": "python-developer",
        "title": "Python Developer",
        "category": "Backend Engineering",
        "description": "Builds reliable backend services, automation scripts, REST APIs, and database-driven web applications in Python.",
        "avg_timeline_weeks": 12,
        "icon": "bi-filetype-py",
        "skills": [
            ("Python", "Essential", "Programming Languages", 1.4, "Idiomatic Python, typing, virtual environments, and modules."),
            ("Object-Oriented Programming", "Essential", "Core CS", 1.1, "Clean class hierarchies, SOLID principles, and patterns."),
            ("Data Structures & Algorithms", "Essential", "Core CS", 1.1, "Problem-solving with lists, dicts, trees, and complexity analysis."),
            ("SQL", "Essential", "Databases & Querying", 1.1, "Schema design, indexing, and relational queries."),
            ("Git", "Essential", "Tools & DevOps", 1.0, "Branching, pull requests, and clean commit workflows."),
            ("Flask", "Intermediate", "Backend & APIs", 1.1, "Lightweight web applications and RESTful services."),
            ("Django", "Intermediate", "Backend & APIs", 1.1, "Full-featured ORM, admin, and backend web architecture."),
            ("REST APIs", "Intermediate", "Backend & APIs", 1.2, "Designing JSON endpoints, status codes, and validation."),
            ("PostgreSQL", "Intermediate", "Databases & Querying", 1.0, "Production relational database management."),
            ("Unit Testing", "Intermediate", "Tools & DevOps", 1.0, "Writing automated test suites with Pytest or unittest."),
            ("FastAPI", "Advanced", "Backend & APIs", 1.0, "High-performance async APIs with OpenAPI schemas."),
            ("Docker", "Advanced", "Tools & DevOps", 1.0, "Packaging Python apps for reproducible deployment."),
        ],
    },
    {
        "slug": "java-developer",
        "title": "Java Developer",
        "category": "Enterprise Backend",
        "description": "Develops robust, scalable enterprise applications and microservices using Java, Spring Boot, and relational databases.",
        "avg_timeline_weeks": 14,
        "icon": "bi-cup-hot",
        "skills": [
            ("Java", "Essential", "Programming Languages", 1.4, "Core Java, Collections, Streams, and concurrency basics."),
            ("Object-Oriented Programming", "Essential", "Core CS", 1.2, "Abstraction, encapsulation, inheritance, and polymorphism."),
            ("Data Structures & Algorithms", "Essential", "Core CS", 1.1, "Coding interview readiness and algorithmic efficiency."),
            ("SQL", "Essential", "Databases & Querying", 1.1, "Relational modeling and query optimization."),
            ("Git", "Essential", "Tools & DevOps", 0.9, "Source control collaboration."),
            ("Spring Boot", "Intermediate", "Backend & APIs", 1.3, "Dependency injection, auto-configuration, and REST controllers."),
            ("Hibernate", "Intermediate", "Backend & APIs", 1.1, "JPA entity mapping and persistence optimization."),
            ("REST APIs", "Intermediate", "Backend & APIs", 1.1, "Building enterprise HTTP APIs and DTO validation."),
            ("Maven & Gradle", "Intermediate", "Tools & DevOps", 0.9, "Build automation and dependency management."),
            ("Unit Testing", "Intermediate", "Tools & DevOps", 1.0, "Testing services with JUnit and Mockito."),
            ("Microservices", "Advanced", "Backend & APIs", 1.1, "Service boundaries, resilience, and inter-service APIs."),
            ("Docker", "Advanced", "Tools & DevOps", 1.0, "Containerizing Spring Boot services."),
        ],
    },
    {
        "slug": "web-developer",
        "title": "Web Developer",
        "category": "Frontend & Web",
        "description": "Crafts responsive, accessible, interactive websites and modern client-side web applications with clean UI/UX.",
        "avg_timeline_weeks": 10,
        "icon": "bi-window-desktop",
        "skills": [
            ("HTML", "Essential", "Web & Frontend", 1.2, "Semantic HTML5 markup and document structure."),
            ("CSS", "Essential", "Web & Frontend", 1.2, "Modern layouts with Flexbox, CSS Grid, and animations."),
            ("JavaScript", "Essential", "Programming Languages", 1.3, "DOM manipulation, async/await, and ES6+ fundamentals."),
            ("Responsive Design", "Essential", "Web & Frontend", 1.1, "Adaptive layouts across mobile, tablet, and desktop."),
            ("Git", "Essential", "Tools & DevOps", 0.9, "Version control and GitHub workflows."),
            ("React", "Intermediate", "Web & Frontend", 1.2, "Component-driven UI development and hooks."),
            ("Bootstrap", "Intermediate", "Web & Frontend", 0.9, "Rapid responsive grid and UI component styling."),
            ("Tailwind CSS", "Intermediate", "Web & Frontend", 1.0, "Utility-first modern design systems."),
            ("REST APIs", "Intermediate", "Backend & APIs", 1.0, "Consuming backend JSON APIs cleanly with Fetch."),
            ("TypeScript", "Advanced", "Programming Languages", 1.1, "Type-safe frontend engineering at scale."),
            ("Web Accessibility", "Advanced", "Web & Frontend", 0.9, "ARIA semantics, keyboard navigation, and contrast compliance."),
            ("Communication", "Essential", "Soft Skills", 0.9, "Collaborating with designers and product stakeholders."),
        ],
    },
    {
        "slug": "software-engineer",
        "title": "Software Engineer",
        "category": "Core Software Engineering",
        "description": "Designs, builds, tests, and maintains reliable software systems grounded in strong CS fundamentals and engineering practices.",
        "avg_timeline_weeks": 14,
        "icon": "bi-code-slash",
        "skills": [
            ("Python", "Essential", "Programming Languages", 1.1, "General-purpose programming and scripting fluency."),
            ("Java", "Essential", "Programming Languages", 1.1, "Strongly typed object-oriented application development."),
            ("Data Structures & Algorithms", "Essential", "Core CS", 1.4, "Trees, graphs, dynamic programming, and time-space complexity."),
            ("Object-Oriented Programming", "Essential", "Core CS", 1.2, "Modular software design and clean abstractions."),
            ("SQL", "Essential", "Databases & Querying", 1.1, "Relational data storage and query design."),
            ("Git", "Essential", "Tools & DevOps", 1.0, "Branching strategies and code review workflows."),
            ("Operating Systems", "Intermediate", "Core CS", 1.0, "Processes, threads, memory, and Linux command-line fluency."),
            ("REST APIs", "Intermediate", "Backend & APIs", 1.1, "Designing reliable client-server interfaces."),
            ("Unit Testing", "Intermediate", "Tools & DevOps", 1.0, "Writing maintainable unit and integration tests."),
            ("Problem Solving", "Essential", "Soft Skills", 1.1, "Breaking down ambiguous technical problems methodically."),
            ("System Design", "Advanced", "Core CS", 1.2, "Caching, load balancing, databases, and scalable architectures."),
            ("Docker", "Advanced", "Tools & DevOps", 1.0, "Standardized build and runtime environments."),
            ("CI/CD", "Advanced", "Tools & DevOps", 1.0, "Automated testing and deployment pipelines."),
        ],
    },
    {
        "slug": "full-stack-developer",
        "title": "Full Stack Developer",
        "category": "Full Stack Web",
        "description": "Builds end-to-end web products spanning responsive React frontends, backend APIs, databases, and cloud deployment.",
        "avg_timeline_weeks": 16,
        "icon": "bi-layers",
        "skills": [
            ("HTML", "Essential", "Web & Frontend", 1.0, "Semantic web structure."),
            ("CSS", "Essential", "Web & Frontend", 1.0, "Responsive layout and styling systems."),
            ("JavaScript", "Essential", "Programming Languages", 1.3, "Core client and server-side language."),
            ("SQL", "Essential", "Databases & Querying", 1.1, "Relational schema design and querying."),
            ("Git", "Essential", "Tools & DevOps", 1.0, "Team collaboration and version control."),
            ("React", "Intermediate", "Web & Frontend", 1.2, "Interactive single-page applications and state flows."),
            ("Node.js", "Intermediate", "Backend & APIs", 1.2, "Server-side JavaScript runtime."),
            ("Express.js", "Intermediate", "Backend & APIs", 1.1, "Routing, middleware, and RESTful backend APIs."),
            ("REST APIs", "Intermediate", "Backend & APIs", 1.1, "API contract design and error handling."),
            ("MongoDB", "Intermediate", "Databases & Querying", 1.0, "Document data modeling for web applications."),
            ("PostgreSQL", "Intermediate", "Databases & Querying", 1.0, "ACID-compliant relational backend storage."),
            ("Authentication & Security", "Advanced", "Backend & APIs", 1.1, "JWT/session auth, password hashing, and CORS/CSRF protection."),
            ("Docker", "Advanced", "Tools & DevOps", 1.0, "Multi-container full-stack local and cloud deployment."),
            ("Cloud Computing", "Advanced", "Tools & DevOps", 1.0, "Hosting full-stack apps and managed databases in the cloud."),
        ],
    },
] + BRANCH_JOB_ROLES


# Genuine curated learning resources across Coursera, Udemy, NPTEL, freeCodeCamp, YouTube
# Tuple: (skill_name, title, platform, url, duration, level, is_verified, pricing, alt_platform, alt_url)
COURSES = [
    ("Python", "Programming for Everybody (Getting Started with Python)", "Coursera", "https://www.coursera.org/learn/python", "18 hours", "Beginner", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/scientific-computing-with-python/"),
    ("Python", "Scientific Computing with Python", "freeCodeCamp", "https://www.freecodecamp.org/learn/scientific-computing-with-python/", "30 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/learn/python"),
    ("Java", "Java Programming and Software Engineering Fundamentals", "Coursera", "https://www.coursera.org/specializations/java-programming", "36 hours", "Beginner", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106105191"),
    ("Java", "Programming in Java", "NPTEL", "https://nptel.ac.in/courses/106105191", "32 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/specializations/java-programming"),
    ("JavaScript", "JavaScript Algorithms and Data Structures", "freeCodeCamp", "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures-v8/", "40 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=javascript"),
    ("TypeScript", "Learn TypeScript – Full Tutorial", "freeCodeCamp", "https://www.youtube.com/watch?v=30LWjhZzg50", "5 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=typescript"),
    ("C++", "Programming in Modern C++", "NPTEL", "https://nptel.ac.in/courses/106105151", "30 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=c%2B%2B+programming"),
    ("C", "Problem Solving through Programming in C", "NPTEL", "https://nptel.ac.in/courses/106105171", "28 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=c+programming"),
    ("SQL", "SQL for Data Science", "Coursera", "https://www.coursera.org/learn/sql-for-data-science", "14 hours", "Beginner", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/"),
    ("SQL", "Relational Database Certification", "freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/", "30 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/learn/sql-for-data-science"),
    ("HTML", "Responsive Web Design Certification", "freeCodeCamp", "https://www.freecodecamp.org/learn/2022/responsive-web-design/", "25 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=html5"),
    ("CSS", "CSS Tutorial – Full Course for Beginners", "YouTube", "https://www.youtube.com/watch?v=OXGznpKZ_sA", "11 hours", "Beginner", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/2022/responsive-web-design/"),
    ("Statistics", "Statistics with Python Specialization", "Coursera", "https://www.coursera.org/specializations/statistics-with-python", "28 hours", "Beginner", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/111105041"),
    ("Statistics", "Descriptive & Inferential Statistics for Data Science", "NPTEL", "https://nptel.ac.in/courses/111105041", "24 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/specializations/statistics-with-python"),
    ("Pandas", "Data Analysis with Python (Pandas & NumPy)", "freeCodeCamp", "https://www.freecodecamp.org/learn/data-analysis-with-python/", "20 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=pandas+python"),
    ("NumPy", "Python NumPy Tutorial for Beginners", "YouTube", "https://www.youtube.com/watch?v=QUT1VHiLmmI", "4 hours", "Beginner", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/data-analysis-with-python/"),
    ("Data Visualization", "Data Visualization with Python", "Coursera", "https://www.coursera.org/learn/python-for-data-visualization", "16 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/data-visualization/"),
    ("Matplotlib", "Data Visualization in Python with Matplotlib", "YouTube", "https://www.youtube.com/watch?v=DAQNHzOcO5A", "4 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/learn/python-for-data-visualization"),
    ("Seaborn", "Data Visualization with Python & Seaborn", "Coursera", "https://www.coursera.org/learn/python-for-data-visualization", "16 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=seaborn+python+full+course"),
    ("Tableau", "Data Visualization with Tableau Specialization", "Coursera", "https://www.coursera.org/specializations/data-visualization", "24 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "Udemy", "https://www.udemy.com/courses/search/?q=tableau"),
    ("Power BI", "Microsoft Power BI Data Analyst", "Coursera", "https://www.coursera.org/professional-certificates/microsoft-power-bi-data-analyst", "32 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=power+bi+full+course"),
    ("Excel", "Excel Skills for Business Specialization", "Coursera", "https://www.coursera.org/specializations/excel", "22 hours", "Beginner", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=excel+data+analysis+course"),
    ("Data Cleaning", "Getting and Cleaning Data", "Coursera", "https://www.coursera.org/learn/data-cleaning", "18 hours", "Beginner", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/data-analysis-with-python/"),
    ("Machine Learning", "Machine Learning Specialization (Andrew Ng)", "Coursera", "https://www.coursera.org/specializations/machine-learning-introduction", "45 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106106139"),
    ("Machine Learning", "Introduction to Machine Learning", "NPTEL", "https://nptel.ac.in/courses/106106139", "24 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/specializations/machine-learning-introduction"),
    ("Scikit-learn", "Machine Learning with Python and Scikit-Learn", "freeCodeCamp", "https://www.youtube.com/watch?v=hDKCxebp88A", "18 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=scikit-learn"),
    ("Deep Learning", "Deep Learning Specialization", "Coursera", "https://www.coursera.org/specializations/deep-learning", "48 hours", "Advanced", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106106184"),
    ("Deep Learning", "Deep Learning (IIT Madras)", "NPTEL", "https://nptel.ac.in/courses/106106184", "36 hours", "Advanced", 1, "Free", "Coursera", "https://www.coursera.org/specializations/deep-learning"),
    ("TensorFlow", "DeepLearning.AI TensorFlow Developer Certificate", "Coursera", "https://www.coursera.org/professional-certificates/tensorflow-in-practice", "36 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/machine-learning-with-python/"),
    ("PyTorch", "PyTorch for Deep Learning & Machine Learning", "YouTube", "https://www.youtube.com/watch?v=V_xro1bcAuA", "25 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=pytorch"),
    ("Natural Language Processing", "Natural Language Processing Specialization", "Coursera", "https://www.coursera.org/specializations/natural-language-processing", "40 hours", "Advanced", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=natural+language+processing+spacy+nltk"),
    ("Computer Vision", "Computer Vision with Python & OpenCV", "Coursera", "https://www.coursera.org/search?query=computer+vision+opencv", "20 hours", "Intermediate", 0, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=opencv+python+full+course"),
    ("Feature Engineering", "Feature Engineering for Machine Learning", "Udemy", "https://www.udemy.com/courses/search/?q=feature+engineering+machine+learning", "12 hours", "Intermediate", 0, "Paid", "Coursera", "https://www.coursera.org/search?query=feature+engineering"),
    ("MLOps", "Machine Learning Engineering for Production (MLOps)", "Coursera", "https://www.coursera.org/specializations/machine-learning-engineering-for-production-mlops", "38 hours", "Advanced", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=mlops+full+course"),
    ("React", "Front End Development Libraries (React & Redux)", "freeCodeCamp", "https://www.freecodecamp.org/learn/front-end-development-libraries/", "30 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=react"),
    ("Angular", "Angular Web Development Track", "Coursera", "https://www.coursera.org/search?query=angular+framework", "20 hours", "Intermediate", 0, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=angular+full+course"),
    ("Vue.js", "Vue.js Frontend Development", "Coursera", "https://www.coursera.org/search?query=vue+js", "15 hours", "Intermediate", 0, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=vue+js+full+course"),
    ("Bootstrap", "Bootstrap CSS Framework – Full Course", "YouTube", "https://www.youtube.com/watch?v=-qfEOE4vtxE", "4 hours", "Beginner", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/front-end-development-libraries/"),
    ("Tailwind CSS", "Tailwind CSS Full Course for Beginners", "YouTube", "https://www.youtube.com/watch?v=lCxcTsOHrjo", "4 hours", "Intermediate", 1, "Free", "Udemy", "https://www.udemy.com/courses/search/?q=tailwind+css"),
    ("Responsive Design", "Responsive Web Design Principles", "freeCodeCamp", "https://www.freecodecamp.org/learn/2022/responsive-web-design/", "15 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=responsive+web+design"),
    ("Web Accessibility", "Web Accessibility & WCAG Essentials", "Udemy", "https://www.udemy.com/courses/search/?q=web+accessibility+wcag", "8 hours", "Advanced", 0, "Paid", "Coursera", "https://www.coursera.org/search?query=web+accessibility"),
    ("State Management", "Front End State Management (Redux & Context)", "freeCodeCamp", "https://www.freecodecamp.org/learn/front-end-development-libraries/", "12 hours", "Intermediate", 1, "Free", "Udemy", "https://www.udemy.com/courses/search/?q=redux+state+management"),
    ("Flask", "Flask Course – Python Web Application Development", "YouTube", "https://www.youtube.com/watch?v=Qr4QMBUPxWo", "6 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=python+flask"),
    ("Django", "Django for Everybody Specialization", "Coursera", "https://www.coursera.org/specializations/django", "28 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=django+full+course"),
    ("FastAPI", "Python API Development (FastAPI Full Course)", "freeCodeCamp", "https://www.youtube.com/watch?v=0sOvCWFmrtA", "19 hours", "Advanced", 1, "Free", "Udemy", "https://www.udemy.com/courses/search/?q=fastapi+python"),
    ("Node.js", "Back End Development and APIs (Node.js & Express)", "freeCodeCamp", "https://www.freecodecamp.org/learn/back-end-development-and-apis/", "25 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=node+js"),
    ("Express.js", "Node.js and Express.js – Full Course", "YouTube", "https://www.youtube.com/watch?v=Oe421EPjeBE", "8 hours", "Intermediate", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/back-end-development-and-apis/"),
    ("Spring Boot", "Spring Boot & Java Microservices Masterclass", "Udemy", "https://www.udemy.com/courses/search/?q=spring+boot+microservices", "28 hours", "Intermediate", 0, "Paid", "Coursera", "https://www.coursera.org/learn/google-cloud-java-spring"),
    ("Hibernate", "Hibernate and Spring Data JPA Guide", "Udemy", "https://www.udemy.com/courses/search/?q=hibernate+spring+data+jpa", "14 hours", "Intermediate", 0, "Paid", "YouTube", "https://www.youtube.com/results?search_query=hibernate+spring+data+jpa"),
    ("REST APIs", "APIs for Beginners – How to Use & Design REST APIs", "freeCodeCamp", "https://www.youtube.com/watch?v=GZvSYJDk-us", "3 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=rest+api"),
    ("Authentication & Security", "Web Security & OAuth/JWT Authentication", "Udemy", "https://www.udemy.com/courses/search/?q=jwt+oauth+web+security", "10 hours", "Advanced", 0, "Paid", "Coursera", "https://www.coursera.org/search?query=web+security+authentication"),
    ("Microservices", "Building Scalable Java Microservices with Spring Boot", "Coursera", "https://www.coursera.org/learn/google-cloud-java-spring", "18 hours", "Advanced", 1, "Free Audit / Paid Certificate", "Udemy", "https://www.udemy.com/courses/search/?q=microservices"),
    ("PostgreSQL", "Learn PostgreSQL Tutorial – Full Course", "freeCodeCamp", "https://www.youtube.com/watch?v=qw--VYLpxG4", "5 hours", "Intermediate", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/"),
    ("MySQL", "SQL Tutorial – Full Database Course (MySQL)", "YouTube", "https://www.youtube.com/watch?v=HXV3zeQKqGY", "4 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/learn/sql-for-data-science"),
    ("SQLite", "Relational Database & SQLite Fundamentals", "freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/", "15 hours", "Beginner", 1, "Free", "YouTube", "https://www.youtube.com/results?search_query=sqlite+python+tutorial"),
    ("MongoDB", "Complete MongoDB Tutorial", "YouTube", "https://www.youtube.com/watch?v=ExcRbA7fy_A", "6 hours", "Intermediate", 1, "Free", "freeCodeCamp", "https://www.freecodecamp.org/learn/back-end-development-and-apis/"),
    ("Data Structures & Algorithms", "Data Structures and Algorithms Specialization", "Coursera", "https://www.coursera.org/specializations/data-structures-algorithms", "50 hours", "Intermediate", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106106145"),
    ("Data Structures & Algorithms", "Programming, Data Structures and Algorithms using Python", "NPTEL", "https://nptel.ac.in/courses/106106145", "24 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/specializations/data-structures-algorithms"),
    ("Object-Oriented Programming", "Object Oriented Programming in Java", "Coursera", "https://www.coursera.org/learn/object-oriented-java", "22 hours", "Beginner", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106105191"),
    ("System Design", "Software Design and Architecture Specialization", "Coursera", "https://www.coursera.org/specializations/software-design-architecture", "32 hours", "Advanced", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=system+design+interview+course"),
    ("Operating Systems", "Introduction to Operating Systems (IIT Madras)", "NPTEL", "https://nptel.ac.in/courses/106106144", "28 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=operating+systems"),
    ("Git", "Version Control with Git", "Coursera", "https://www.coursera.org/learn/version-control-with-git", "10 hours", "Beginner", 1, "Free Audit / Paid Certificate", "freeCodeCamp", "https://www.freecodecamp.org/learn/relational-database/"),
    ("Docker", "Docker Tutorial for Beginners – Full DevOps Course", "freeCodeCamp", "https://www.youtube.com/watch?v=fqMOX6JJhGo", "4 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=docker+containers"),
    ("Kubernetes", "Kubernetes Tutorial for Beginners (Full 4h Course)", "YouTube", "https://www.youtube.com/watch?v=X48VuDVv0do", "4 hours", "Advanced", 1, "Free", "Coursera", "https://www.coursera.org/search?query=kubernetes"),
    ("CI/CD", "Continuous Integration and DevOps Pipelines", "Coursera", "https://www.coursera.org/learn/continuous-integration-and-continuous-delivery-ci-cd", "14 hours", "Advanced", 1, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=github+actions+cicd+tutorial"),
    ("Cloud Computing", "Cloud Computing (IIT Kharagpur)", "NPTEL", "https://nptel.ac.in/courses/106105167", "24 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=cloud+computing+aws"),
    ("Unit Testing", "Software Testing and Automation", "NPTEL", "https://nptel.ac.in/courses/106105150", "20 hours", "Intermediate", 1, "Free", "Coursera", "https://www.coursera.org/search?query=software+unit+testing"),
    ("Maven & Gradle", "Apache Maven & Gradle Build Automation", "Udemy", "https://www.udemy.com/courses/search/?q=maven+gradle+java", "6 hours", "Intermediate", 0, "Paid", "YouTube", "https://www.youtube.com/results?search_query=maven+gradle+java+tutorial"),
    ("Communication", "Technical Communication & Presentation Skills", "NPTEL", "https://nptel.ac.in/courses/109104031", "12 hours", "Beginner", 1, "Free", "Coursera", "https://www.coursera.org/search?query=technical+communication"),
    ("Problem Solving", "Computational Thinking for Problem Solving", "Coursera", "https://www.coursera.org/learn/computational-thinking-problem-solving", "16 hours", "Beginner", 1, "Free Audit / Paid Certificate", "NPTEL", "https://nptel.ac.in/courses/106106145"),
    ("Teamwork", "Agile & Software Engineering Collaboration", "Coursera", "https://www.coursera.org/search?query=agile+software+development+teamwork", "12 hours", "Beginner", 0, "Free Audit / Paid Certificate", "YouTube", "https://www.youtube.com/results?search_query=agile+scrum+for+beginners"),
] + BRANCH_COURSES


SAMPLE_RESUMES = [
    {
        "title": "Aarav Sharma — B.Tech CSE (Data Science Student)",
        "email": "aarav.sharma@eng.edu",
        "college": "National Institute of Engineering",
        "branch": "Computer Science & Engineering",
        "graduation_year": 2026,
        "role_slug": "data-scientist",
        "resume_filename": "sample_aarav_datascience_resume.txt",
        "resume_text": (
            "AARAV SHARMA\n"
            "B.Tech Computer Science & Engineering (2026) | GPA: 8.6/10\n"
            "Email: aarav.sharma@eng.edu | GitHub: github.com/aarav-ds\n\n"
            "OBJECTIVE\n"
            "Final-year engineering student passionate about data science, analytics, and predictive modeling.\n\n"
            "TECHNICAL SKILLS\n"
            "Languages: Python, SQL, C++\n"
            "Data Libraries: Pandas, NumPy, Matplotlib, Seaborn\n"
            "Tools: Git, Jupyter Notebook, MySQL, Excel\n"
            "Soft Skills: Communication, Problem Solving, Teamwork\n\n"
            "ACADEMIC PROJECTS\n"
            "1. Student Placement Prediction Dashboard\n"
            "- Cleaned 5,000+ academic records using Python, Pandas, and NumPy.\n"
            "- Wrote SQL queries against MySQL to compute cohort placement metrics and visualized trends in Matplotlib.\n"
            "2. Campus Energy Consumption EDA\n"
            "- Performed exploratory data analysis and statistical summaries on hourly smart-meter readings.\n"
        ),
    },
    {
        "title": "Priya Nair — Final Year ISE (Full Stack Aspirant)",
        "email": "priya.nair@eng.edu",
        "college": "RV College of Engineering",
        "branch": "Information Science & Engineering",
        "graduation_year": 2026,
        "role_slug": "full-stack-developer",
        "resume_filename": "sample_priya_fullstack_resume.txt",
        "resume_text": (
            "PRIYA NAIR\n"
            "B.E. Information Science & Engineering (2026)\n"
            "Email: priya.nair@eng.edu\n\n"
            "SUMMARY\n"
            "Aspiring Full Stack Developer experienced in building responsive web applications and REST APIs.\n\n"
            "SKILLS\n"
            "Frontend: HTML5, CSS3, JavaScript, React, Bootstrap, Responsive Design\n"
            "Backend & DB: Python, Flask, Node.js, SQL, MySQL, REST APIs\n"
            "Tools: Git, GitHub, VS Code\n"
            "Soft Skills: Communication, Problem Solving\n\n"
            "PROJECTS\n"
            "- College Event Portal: Built with React, Bootstrap, and Node.js REST APIs backed by MySQL.\n"
            "- Resume Keyword Highlighter: Flask web utility using Python and HTML/CSS.\n"
        ),
    },
]


def seed_database():
    """Populate roles, skills, courses, and sample demo student analyses idempotently."""
    with get_connection() as conn:
        # 1. Seed job roles and required skills
        for role in JOB_ROLES:
            conn.execute(
                """
                INSERT INTO job_roles (slug, title, category, description, avg_timeline_weeks, icon)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    title = excluded.title,
                    category = excluded.category,
                    description = excluded.description,
                    avg_timeline_weeks = excluded.avg_timeline_weeks,
                    icon = excluded.icon
                """,
                (
                    role["slug"],
                    role["title"],
                    role["category"],
                    role["description"],
                    role["avg_timeline_weeks"],
                    role["icon"],
                ),
            )
            role_row = conn.execute("SELECT id FROM job_roles WHERE slug = ?", (role["slug"],)).fetchone()
            role_id = role_row["id"]

            for skill_name, tier, category, weight, desc in role["skills"]:
                conn.execute(
                    """
                    INSERT INTO role_skills (role_id, skill_name, tier, category, weight, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(role_id, skill_name) DO UPDATE SET
                        tier = excluded.tier,
                        category = excluded.category,
                        weight = excluded.weight,
                        description = excluded.description
                    """,
                    (role_id, skill_name, tier, category, weight, desc),
                )

        # 2. Seed curated courses and migrate any outdated broken URL in place
        conn.execute(
            """
            UPDATE courses
            SET course_title = 'Software Design and Architecture Specialization',
                platform = 'Coursera',
                url = 'https://www.coursera.org/specializations/software-design-architecture',
                duration = '32 hours',
                level = 'Advanced',
                is_verified_url = 1,
                pricing = 'Free Audit / Paid Certificate',
                alternative_platform = 'YouTube',
                alternative_url = 'https://www.youtube.com/results?search_query=system+design+interview+course'
            WHERE url = 'https://www.youtube.com/watch?v=F2FmTdL3_4k'
              AND NOT EXISTS (
                  SELECT 1 FROM courses WHERE skill_name = 'System Design' AND course_title = 'Software Design and Architecture Specialization'
              )
            """
        )
        conn.execute("DELETE FROM courses WHERE url = ?", ("https://www.youtube.com/watch?v=F2FmTdL3_4k",))
        for skill_name, title, platform, url, duration, level, is_verified, pricing, alt_platform, alt_url in COURSES:
            conn.execute(
                """
                INSERT INTO courses (
                    skill_name, course_title, platform, url, duration, level,
                    is_verified_url, pricing, alternative_platform, alternative_url
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(skill_name, course_title) DO UPDATE SET
                    platform = excluded.platform,
                    url = excluded.url,
                    duration = excluded.duration,
                    level = excluded.level,
                    is_verified_url = excluded.is_verified_url,
                    pricing = excluded.pricing,
                    alternative_platform = excluded.alternative_platform,
                    alternative_url = excluded.alternative_url
                """,
                (skill_name, title, platform, url, duration, level, is_verified, pricing, alt_platform, alt_url),
            )

        # 2b. Seed engineering branches
        for code, name, short_label, desc in ENGINEERING_BRANCHES:
            conn.execute(
                """
                INSERT INTO engineering_branches (code, name, short_label, description)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(code) DO UPDATE SET
                    name = excluded.name,
                    short_label = excluded.short_label,
                    description = excluded.description
                """,
                (code, name, short_label, desc),
            )

        # 2c. Seed branch career paths linked to job_roles
        role_id_by_title = {
            row["title"]: row["id"]
            for row in conn.execute("SELECT id, title FROM job_roles").fetchall()
        }
        for branch_code, paths in BRANCH_CAREER_PATHS.items():
            for career_title, desc, is_primary in paths:
                conn.execute(
                    """
                    INSERT INTO branch_career_paths (branch_code, role_id, career_title, description, is_primary)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(branch_code, career_title) DO UPDATE SET
                        role_id = excluded.role_id,
                        description = excluded.description,
                        is_primary = excluded.is_primary
                    """,
                    (branch_code, role_id_by_title.get(career_title), career_title, desc, is_primary),
                )

        # 2d. Seed branch-based curated skills across the 5 categories
        for branch_code, b_skills in BRANCH_SKILLS.items():
            for skill_name, skill_cat, desc in b_skills:
                conn.execute(
                    """
                    INSERT INTO branch_skills (branch_code, skill_name, skill_category, description)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(branch_code, skill_name) DO UPDATE SET
                        skill_category = excluded.skill_category,
                        description = excluded.description
                    """,
                    (branch_code, skill_name, skill_cat, desc),
                )

        # Non-destructive backfill for demo users' empty Phase 1 profile fields
        conn.execute(
            """
            UPDATE users
            SET branch = CASE WHEN branch = 'Computer Science & Engineering' THEN 'Computer Science Engineering (CSE)' ELSE branch END,
                current_semester = COALESCE(current_semester, 7),
                career_interests = CASE WHEN COALESCE(career_interests, '') = '' THEN 'Artificial Intelligence & Data Science, Software & Web Development' ELSE career_interests END,
                preferred_career_path = CASE WHEN COALESCE(preferred_career_path, '') = '' THEN 'Data Scientist' ELSE preferred_career_path END
            WHERE email = 'aarav.sharma@eng.edu'
            """
        )
        conn.execute(
            """
            UPDATE users
            SET branch = CASE WHEN branch = 'Information Science & Engineering' THEN 'Information Science (ISE)' ELSE branch END,
                current_semester = COALESCE(current_semester, 7),
                career_interests = CASE WHEN COALESCE(career_interests, '') = '' THEN 'Software & Web Development, Cybersecurity & Cloud' ELSE career_interests END,
                preferred_career_path = CASE WHEN COALESCE(preferred_career_path, '') = '' THEN 'Full Stack Developer' ELSE preferred_career_path END
            WHERE email = 'priya.nair@eng.edu'
            """
        )

        # 2e. Seed technical assessment topics, branch mappings, and question bank
        from modules.questions import ASSESSMENT_TOPICS, BRANCH_TOPIC_LINKS, get_all_questions

        for slug, title, mapped_skill, desc, icon in ASSESSMENT_TOPICS:
            conn.execute(
                """
                INSERT INTO assessment_topics (slug, title, mapped_skill_name, description, icon)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    title = excluded.title,
                    mapped_skill_name = excluded.mapped_skill_name,
                    description = excluded.description,
                    icon = excluded.icon
                """,
                (slug, title, mapped_skill, desc, icon),
            )

        topic_id_by_slug = {
            row["slug"]: row["id"]
            for row in conn.execute("SELECT id, slug FROM assessment_topics").fetchall()
        }

        for branch_code, topic_slugs in BRANCH_TOPIC_LINKS.items():
            for sort_idx, t_slug in enumerate(topic_slugs, start=1):
                tid = topic_id_by_slug.get(t_slug)
                if tid:
                    conn.execute(
                        """
                        INSERT INTO branch_assessment_topics (branch_code, topic_id, sort_order)
                        VALUES (?, ?, ?)
                        ON CONFLICT(branch_code, topic_id) DO UPDATE SET
                            sort_order = excluded.sort_order
                        """,
                        (branch_code, tid, sort_idx),
                    )

        existing_q_count = conn.execute("SELECT COUNT(*) AS c FROM assessment_questions").fetchone()["c"]
        all_questions = get_all_questions()
        expected_q_count = sum(len(q_list) for diff_map in all_questions.values() for q_list in diff_map.values())
        if existing_q_count < expected_q_count:
            for t_slug, diff_map in all_questions.items():
                tid = topic_id_by_slug.get(t_slug)
                if not tid:
                    continue
                for difficulty, q_list in diff_map.items():
                    for q_text, oa, ob, oc, od, ans, exp in q_list:
                        conn.execute(
                            """
                            INSERT INTO assessment_questions (
                                topic_id, difficulty, question_text,
                                option_a, option_b, option_c, option_d,
                                correct_option, explanation
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT(topic_id, difficulty, question_text) DO UPDATE SET
                                option_a = excluded.option_a,
                                option_b = excluded.option_b,
                                option_c = excluded.option_c,
                                option_d = excluded.option_d,
                                correct_option = excluded.correct_option,
                                explanation = excluded.explanation
                            """,
                            (tid, difficulty, q_text, oa, ob, oc, od, ans, exp),
                        )

        # 2d. Seed Phase 3 Project Catalog & Learning Resources (idempotent upsert)
        import json as _json

        for proj in PROJECTS_CATALOG:
            conn.execute(
                """
                INSERT INTO projects_catalog (
                    slug, title, short_description, branch_code, difficulty,
                    required_skills_json, gained_skills_json, tools_json,
                    estimated_duration, implementation_steps_json, expected_outcome, career_tags_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO UPDATE SET
                    title = excluded.title,
                    short_description = excluded.short_description,
                    branch_code = excluded.branch_code,
                    difficulty = excluded.difficulty,
                    required_skills_json = excluded.required_skills_json,
                    gained_skills_json = excluded.gained_skills_json,
                    tools_json = excluded.tools_json,
                    estimated_duration = excluded.estimated_duration,
                    implementation_steps_json = excluded.implementation_steps_json,
                    expected_outcome = excluded.expected_outcome,
                    career_tags_json = excluded.career_tags_json
                """,
                (
                    proj["slug"],
                    proj["title"],
                    proj["short_description"],
                    proj["branch_code"],
                    proj["difficulty"],
                    _json.dumps(proj["required_skills"]),
                    _json.dumps(proj["gained_skills"]),
                    _json.dumps(proj["tools"]),
                    proj["estimated_duration"],
                    _json.dumps(proj["implementation_steps"]),
                    proj["expected_outcome"],
                    _json.dumps(proj["career_tags"]),
                ),
            )

        for title, platform, branch_code, skill_topic, resource_type, difficulty, url, is_verified, duration in LEARNING_RESOURCES:
            conn.execute(
                """
                INSERT INTO learning_resources (
                    title, platform, branch_code, skill_topic,
                    resource_type, difficulty, url, is_verified_url, estimated_duration
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(title, platform, url) DO UPDATE SET
                    branch_code = excluded.branch_code,
                    skill_topic = excluded.skill_topic,
                    resource_type = excluded.resource_type,
                    difficulty = excluded.difficulty,
                    is_verified_url = excluded.is_verified_url,
                    estimated_duration = excluded.estimated_duration
                """,
                (title, platform, branch_code, skill_topic, resource_type, difficulty, url, is_verified, duration),
            )

        existing_users = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]

    # 3. Seed demo student profile and initial realistic analyses if database is fresh
    if existing_users == 0:
        from modules.nlp_extractor import extract_skills_from_text
        from modules.skill_matcher import analyze_skill_gap
        from modules.recommender import build_course_recommendations, build_learning_roadmap
        from modules.database import get_job_role_by_id, replace_user_skills_from_resume, save_analysis, save_resume

        for sample in SAMPLE_RESUMES:
            uid = create_user(
                name=sample["title"].split(" — ")[0],
                email=sample["email"],
                college=sample["college"],
                branch=sample["branch"],
                graduation_year=sample["graduation_year"],
            )
            rid = save_resume(
                user_id=uid,
                filename=sample["resume_filename"],
                original_filename=sample["resume_filename"],
                file_type="TXT",
                raw_text=sample["resume_text"],
            )
            extracted = extract_skills_from_text(sample["resume_text"])
            replace_user_skills_from_resume(uid, rid, extracted, preserve_manual=False)

            with get_connection() as conn:
                role_row = conn.execute("SELECT id FROM job_roles WHERE slug = ?", (sample["role_slug"],)).fetchone()
            if role_row:
                role = get_job_role_by_id(role_row["id"])
                user_skills = [s["skill_name"] for s in extracted]
                result = analyze_skill_gap(user_skills, role)
                recs = build_course_recommendations(result)
                roadmap = build_learning_roadmap(result, role)
                # Mark first 2 tasks completed on the first demo student so Progress Tracking looks alive
                if sample["email"] == "aarav.sharma@eng.edu" and len(roadmap) >= 2:
                    roadmap[0]["is_completed"] = 1
                    roadmap[0]["completed_at"] = now_iso()
                    roadmap[1]["is_completed"] = 1
                    roadmap[1]["completed_at"] = now_iso()
                save_analysis(uid, rid, role["id"], result, recs, roadmap)
