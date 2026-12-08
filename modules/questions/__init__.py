"""Curated branch-based technical assessment topics and verified MCQ question bank."""

from modules.questions.cs_aids import CS_AIDS_QUESTIONS
from modules.questions.ece_eee import ECE_EEE_QUESTIONS
from modules.questions.mech_civil_chem import MECH_CIVIL_CHEM_QUESTIONS

ASSESSMENT_TOPICS = [
    # CSE & ISE
    ("prog-c-py-java", "Programming in C, Python & Java", "Python", "Core syntax, pointers, OOP, memory, and control flow across C, Python, and Java.", "bi-code-slash"),
    ("dsa", "Data Structures and Algorithms", "Data Structures & Algorithms", "Arrays, stacks, queues, trees, graphs, sorting, and asymptotic complexity.", "bi-diagram-3"),
    ("dbms", "DBMS", "SQL", "Relational modeling, SQL querying, normalization, transactions, and indexing.", "bi-database"),
    ("os", "Operating Systems", "Operating Systems", "Processes, threads, CPU scheduling, deadlocks, virtual memory, and paging.", "bi-cpu"),
    ("cn", "Computer Networks", "Network Security", "OSI/TCP-IP layers, routing, HTTP, DNS, congestion control, and network security.", "bi-router"),
    ("web-dev", "Web Development", "JavaScript", "HTML5 semantics, CSS layout, DOM, JavaScript async flows, and REST APIs.", "bi-globe2"),

    # AI & DS
    ("ai-python", "Python", "Python", "Pythonic data structures, comprehensions, generators, OOP, and libraries.", "bi-filetype-py"),
    ("statistics", "Statistics", "Statistics", "Probability distributions, expectation, hypothesis testing, and p-values.", "bi-bar-chart"),
    ("machine-learning", "Machine Learning", "Machine Learning", "Regression, classification, bias-variance tradeoff, cross-validation, and ensembles.", "bi-robot"),
    ("data-science", "Data Science", "Pandas", "Exploratory data analysis, Pandas DataFrames, NumPy vectorization, and feature engineering.", "bi-table"),
    ("sql", "SQL", "SQL", "Joins, aggregations, window functions, CTEs, and query optimization.", "bi-server"),
    ("deep-learning", "Deep Learning Basics", "Deep Learning", "Perceptrons, activation functions, backpropagation, CNNs, and regularization.", "bi-layers"),

    # ECE
    ("digital-electronics", "Digital Electronics", "Digital Electronics", "Boolean algebra, Karnaugh maps, combinational circuits, flip-flops, and FSMs.", "bi-motherboard"),
    ("analog-electronics", "Analog Electronics", "Analog Electronics", "Diodes, BJT/MOSFET biasing, op-amps, frequency response, and oscillators.", "bi-soundwave"),
    ("microprocessors", "Microprocessors", "Microcontrollers", "8085/8086/ARM architecture, addressing modes, interrupts, and memory interfacing.", "bi-memory"),
    ("comm-systems", "Communication Systems", "Embedded C", "AM/FM modulation, PCM, Nyquist sampling, SNR, and digital modulation schemes.", "bi-broadcast"),

    # EEE
    ("electrical-machines", "Electrical Machines", "Electrical CAD", "Transformers, DC motors, induction machines, synchronous generators, and efficiency.", "bi-gear-wide-connected"),
    ("power-systems", "Power Systems", "Power Systems", "Transmission lines, per-unit analysis, load flow, fault calculation, and protection.", "bi-lightning-charge"),
    ("circuit-theory", "Circuit Theory", "Analog Electronics", "KVL/KCL, Thevenin/Norton theorems, AC phasors, resonance, and Laplace transients.", "bi-diagram-2"),
    ("control-systems", "Control Systems", "Control Systems", "Transfer functions, Routh-Hurwitz stability, Bode/root-locus plots, and PID control.", "bi-sliders"),

    # Mechanical & Chemical shared + dedicated
    ("thermodynamics", "Thermodynamics", "Thermodynamics", "Laws of thermodynamics, entropy, Carnot/Rankine/Brayton cycles, and phase equilibria.", "bi-thermometer-half"),
    ("manufacturing", "Manufacturing Processes", "Manufacturing Processes", "Casting, metal forming, machining, welding, CNC, and metrology.", "bi-tools"),
    ("eng-mechanics", "Engineering Mechanics", "ANSYS", "Statics, free-body diagrams, friction, kinematics, dynamics, and moments of inertia.", "bi-arrows-move"),
    ("machine-design", "Machine Design", "SolidWorks", "Stress concentration, failure theories, shafts, bearings, gears, and fatigue.", "bi-gear"),

    # Civil
    ("structural-eng", "Structural Engineering", "Structural Analysis", "Bending moment/shear force, determinate trusses, RCC design, and deflection.", "bi-building"),
    ("surveying", "Surveying", "Surveying", "Chain/compass surveying, leveling, theodolite, Total Station, and contouring.", "bi-compass"),
    ("building-materials", "Building Materials", "Construction Management", "Cement hydration, concrete mix grades, aggregates, bricks, timber, and steel.", "bi-bricks"),
    ("geotech-eng", "Geotechnical Engineering", "AutoCAD", "Soil phase relationships, Atterberg limits, compaction, shear strength, and bearing capacity.", "bi-layers-half"),

    # Chemical
    ("chem-process", "Chemical Process Principles", "Process Simulation", "Material and energy balances, recycle/bypass streams, humidity, and stoichiometry.", "bi-flask"),
    ("mass-transfer", "Mass Transfer", "Chemical Reaction Engineering", "Fick's law, distillation, absorption, extraction, and drying fundamentals.", "bi-droplet-half"),
    ("heat-transfer", "Heat Transfer", "Thermodynamics", "Conduction, convection, radiation, LMTD, and heat exchanger design.", "bi-fire"),

    # Other Engineering Branches
    ("eng-quality", "Engineering Quality & Problem Solving", "Quality Control", "Six Sigma DMAIC, statistical process control, FMEA, root-cause analysis, and ISO standards.", "bi-clipboard-check"),
]

BRANCH_TOPIC_LINKS = {
    "CSE": ["prog-c-py-java", "dsa", "dbms", "os", "cn", "web-dev"],
    "ISE": ["prog-c-py-java", "dsa", "dbms", "os", "cn", "web-dev"],
    "AI_DS": ["ai-python", "statistics", "machine-learning", "data-science", "sql", "deep-learning"],
    "ECE": ["digital-electronics", "analog-electronics", "microprocessors", "comm-systems"],
    "EEE": ["electrical-machines", "power-systems", "circuit-theory", "control-systems"],
    "MECH": ["thermodynamics", "manufacturing", "eng-mechanics", "machine-design"],
    "CIVIL": ["structural-eng", "surveying", "building-materials", "geotech-eng"],
    "CHEM": ["chem-process", "thermodynamics", "mass-transfer", "heat-transfer"],
    "OTHER": ["prog-c-py-java", "statistics", "sql", "eng-quality"],
}


def get_all_questions() -> dict[str, dict[str, list[tuple]]]:
    """Return all curated questions keyed by topic_slug -> difficulty -> list of (q, a, b, c, d, ans, exp)."""
    merged = {}
    merged.update(CS_AIDS_QUESTIONS)
    merged.update(ECE_EEE_QUESTIONS)
    merged.update(MECH_CIVIL_CHEM_QUESTIONS)
    return merged
