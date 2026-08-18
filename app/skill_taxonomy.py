"""
Skill taxonomy per category.

This drives:
1. The checklist shown to the user when they choose "select skills manually".
2. The keyword list used to auto-detect skills when a resume is uploaded.

Add/remove skills here to change what's offered across the whole app - single
source of truth.
"""

CATEGORIES = {
    "python_developer": "Python Developer",
    "data_engineer": "Data Engineer",
    "ai_engineer": "AI Engineer",
    "backend_developer": "Backend Developer",
    "fullstack_python_developer": "Full-Stack Python Developer",
}

# Skills common to every category
COMMON_SKILLS = {
    "Languages": ["Python", "SQL"],
    "Version Control": ["Git", "GitHub"],
}

# Skills specific to each category, layered on top of COMMON_SKILLS
CATEGORY_SKILLS = {
    "python_developer": {
        "Frameworks": ["FastAPI", "Django", "Flask"],
        "Databases": ["PostgreSQL", "MySQL", "MongoDB (NoSQL)"],
        "Libraries": ["NumPy", "Pandas", "Requests"],
        "Testing": ["Pytest", "Unittest"],
    },
    "backend_developer": {
        "Frameworks": ["FastAPI", "Django", "Flask"],
        "Databases": ["PostgreSQL", "MySQL", "MongoDB (NoSQL)", "Redis"],
        "API Design": ["REST", "GraphQL", "Authentication (JWT/OAuth)"],
        "DevOps Basics": ["Docker", "CI/CD", "Linux"],
    },
    "fullstack_python_developer": {
        "Backend Frameworks": ["FastAPI", "Django", "Flask"],
        "Frontend": ["React", "JavaScript", "HTML/CSS"],
        "Databases": ["PostgreSQL", "MySQL", "MongoDB (NoSQL)"],
        "Libraries": ["NumPy", "Pandas"],
    },
    "data_engineer": {
        "Databases": ["PostgreSQL", "MySQL", "MongoDB (NoSQL)", "Data Warehousing"],
        "Big Data / Pipelines": ["Apache Spark", "Apache Airflow", "Apache Kafka", "ETL"],
        "Cloud": ["AWS", "GCP", "Azure"],
        "Libraries": ["NumPy", "Pandas", "PySpark"],
    },
    "ai_engineer": {
        "AI/ML Concepts": ["Machine Learning", "Deep Learning", "Generative AI (GenAI)", "NLP", "Computer Vision"],
        "ML Frameworks": ["TensorFlow", "PyTorch", "Scikit-learn"],
        "Libraries": ["NumPy", "Pandas"],
        "LLM Tooling": ["LangChain", "Vector Databases", "Prompt Engineering", "RAG"],
    },
}


def get_taxonomy_for_category(category: str) -> dict:
    """Returns {section_name: [skills]} for a given category, merged with common skills."""
    if category not in CATEGORY_SKILLS:
        return {}
    merged = {**COMMON_SKILLS, **CATEGORY_SKILLS[category]}
    return merged


def get_all_skills_flat() -> list[str]:
    """Flat list of every skill across every category - used for resume keyword scanning."""
    all_skills = set()
    for skills in COMMON_SKILLS.values():
        all_skills.update(skills)
    for cat_skills in CATEGORY_SKILLS.values():
        for skills in cat_skills.values():
            all_skills.update(skills)
    return sorted(all_skills)
