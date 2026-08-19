"""
Question Engine — the core of the AI interviewer.

Generates the NEXT question given: category, experience level, skill/resume
context, and the full Q&A history of THIS session so far. Because the full
history is always fed back in, no two interviews (and no two users) get an
identical question sequence — every question is generated fresh based on
what has already been asked and answered.

Two modes:
1. LLM mode (real interviewer intelligence) - used automatically when
   ANTHROPIC_API_KEY is set in the environment. Uses the Claude API.
2. Fallback mode - a category/level-aware template bank with randomized
   selection and simple keyword-based follow-ups, used when no API key is
   configured, so the whole system is testable end-to-end with zero setup.

Swap points are clearly marked so wiring in the real LLM later is a drop-in
change - no other module needs to change.
"""
import os
import random
import json

from app.skill_taxonomy import CATEGORIES

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

INTERVIEWER_PERSONA = """You are a friendly but professional technical interviewer conducting a
mock interview for an Indian candidate. Speak in clear, simple, natural Indian English -
the kind used in real Indian tech interviews. Keep questions concise (1-3 sentences).
Never repeat a question or topic already covered in this session. Ask exactly ONE
question at a time. Base question difficulty on the candidate's experience level."""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_introduction_prompt(candidate_name: str, avatar_gender: str) -> str:
    """The AI avatar's opening line - not LLM generated, kept deterministic and warm."""
    return (
        f"Hello {candidate_name}, welcome to your mock interview! I'll be your interviewer today. "
        f"Let's begin — please introduce yourself: tell me a bit about your background, "
        f"your experience, and what you've been working on recently."
    )


def generate_next_question(
    category: str,
    level: str,
    skills: list[str],
    resume_summary: str | None,
    qa_history: list[dict],
    minutes_elapsed: float,
    duration_minutes: int,
    force_coding: bool = False,
) -> dict:
    """
    Returns: {"question_text": str, "question_type": "verbal" | "coding"}

    qa_history: list of {"question": str, "answer": str, "type": str} for this session.
    force_coding: if True, the next question must be a coding question (engine decides when).
    """
    if ANTHROPIC_API_KEY:
        try:
            return _generate_with_llm(
                category, level, skills, resume_summary, qa_history,
                minutes_elapsed, duration_minutes, force_coding,
            )
        except Exception:
            # Never let an LLM/network hiccup break a live interview - fall back gracefully.
            pass

    return _generate_with_fallback(category, level, skills, qa_history, force_coding)


def should_ask_coding_question(level: str, qa_history: list[dict], category: str) -> bool:
    """
    Decides if it's time to slot in a coding question.
    Rule of thumb: after the candidate has answered 2-3 verbal questions, and only
    once per interview (kept simple here - can be tuned to ask more for senior levels).
    """
    already_asked_coding = any(qa["type"] == "coding" for qa in qa_history)
    verbal_answered = sum(1 for qa in qa_history if qa["type"] in ("verbal", "introduction"))
    if already_asked_coding:
        return False
    # Freshers get a coding question a bit later (more warm-up); seniors sooner.
    threshold = {"fresher": 4, "junior": 3, "senior": 2}.get(level, 3)
    return verbal_answered >= threshold


def review_code_submission(question_text: str, code_text: str, level: str) -> str:
    """Short AI review of a code submission, used to ask an informed follow-up."""
    if ANTHROPIC_API_KEY:
        try:
            return _review_code_with_llm(question_text, code_text, level)
        except Exception:
            pass
    return _review_code_fallback(code_text)


def generate_final_feedback(
    category: str,
    level: str,
    qa_history: list[dict],
    code_reviews: list[str],
) -> dict:
    """Returns {"rating": int(1-5), "summary": str, "strengths": str, "improvements": str}"""
    if ANTHROPIC_API_KEY:
        try:
            return _generate_feedback_with_llm(category, level, qa_history, code_reviews)
        except Exception:
            pass
    return _generate_feedback_fallback(qa_history)


# ---------------------------------------------------------------------------
# LLM mode (Claude API) - active when ANTHROPIC_API_KEY is set
# ---------------------------------------------------------------------------
def _build_context_block(category, level, skills, resume_summary, qa_history, minutes_elapsed, duration_minutes):
    history_lines = []
    for i, qa in enumerate(qa_history, 1):
        history_lines.append(f"{i}. [{qa['type']}] Q: {qa['question']}\n   A: {qa['answer']}")
    history_text = "\n".join(history_lines) if history_lines else "(none yet - this is the first question)"

    return f"""
Category: {CATEGORIES.get(category, category)}
Experience level: {level}
Candidate skills: {', '.join(skills) if skills else 'not specified'}
Resume summary: {resume_summary or 'not provided'}
Interview duration: {duration_minutes} minutes | Elapsed so far: {minutes_elapsed:.1f} minutes

Questions and answers so far this session:
{history_text}
"""


def _generate_with_llm(category, level, skills, resume_summary, qa_history, minutes_elapsed, duration_minutes, force_coding):
    from anthropic import Anthropic

    client = Anthropic()
    context = _build_context_block(category, level, skills, resume_summary, qa_history, minutes_elapsed, duration_minutes)

    coding_instruction = (
        "Ask a CODING question now - a small, practical coding problem appropriate for this "
        "candidate's level and category. Clearly state where/how they should write the code "
        "(e.g. 'write a Python function that...')."
        if force_coding else
        "Ask the next VERBAL technical or behavioral question. It can be a deeper follow-up "
        "on the candidate's last answer, or a new topic from their skills - vary it naturally "
        "like a real interviewer would."
    )

    prompt = f"""{context}

{coding_instruction}

Respond with ONLY a JSON object, no other text:
{{"question_text": "...", "question_type": "{"coding" if force_coding else "verbal"}"}}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        system=INTERVIEWER_PERSONA,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip()
    text = text.replace("```json", "").replace("```", "").strip()
    data = json.loads(text)
    return {"question_text": data["question_text"], "question_type": data["question_type"]}


def _review_code_with_llm(question_text, code_text, level):
    from anthropic import Anthropic

    client = Anthropic()
    prompt = f"""A candidate ({level} level) was asked this coding question:
"{question_text}"

Their submitted code:
```
{code_text}
```

In 2-3 sentences, briefly assess correctness and quality (for internal interviewer notes,
not shown verbatim to candidate)."""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def _generate_feedback_with_llm(category, level, qa_history, code_reviews):
    from anthropic import Anthropic

    client = Anthropic()
    history_text = "\n".join(
        f"[{qa['type']}] Q: {qa['question']}\nA: {qa['answer']}" for qa in qa_history
    )
    code_text = "\n".join(code_reviews) if code_reviews else "No coding questions asked."

    prompt = f"""Category: {CATEGORIES.get(category, category)} | Level: {level}

Full interview transcript:
{history_text}

Code review notes:
{code_text}

Give final interview feedback. Respond with ONLY a JSON object:
{{"rating": <1-5 integer>, "summary": "...", "strengths": "...", "improvements": "..."}}"""

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    text = response.content[0].text.strip().replace("```json", "").replace("```", "").strip()
    return json.loads(text)


# ---------------------------------------------------------------------------
# Fallback mode - offline, template-based (no API key needed)
# ---------------------------------------------------------------------------
FALLBACK_QUESTION_BANK = {
    "python_developer": {
        "fresher": [
            "What is the difference between a list and a tuple in Python?",
            "Can you explain what a Python dictionary is and give an example use case?",
            "What is the difference between '==' and 'is' in Python?",
            "How do you handle exceptions in Python? Can you give a small example?",
            "What are Python decorators, in simple terms?",
        ],
        "junior": [
            "Can you explain how Python's garbage collection works, at a high level?",
            "What's the difference between a shallow copy and a deep copy?",
            "How would you optimize a Python function that's running slowly on large data?",
            "Explain the difference between multiprocessing and multithreading in Python.",
            "What are context managers and when have you used one?",
        ],
        "senior": [
            "How would you design a rate limiter in Python for an API?",
            "Walk me through how you'd debug a memory leak in a long-running Python service.",
            "How do you approach designing a scalable REST API architecture?",
            "What trade-offs would you consider between synchronous and asynchronous code in Python?",
        ],
    },
    "data_engineer": {
        "fresher": [
            "What is the difference between a data warehouse and a data lake?",
            "Can you explain what ETL means, in your own words?",
            "What is a primary key and why is it important in a database?",
            "What's the difference between SQL and NoSQL databases?",
        ],
        "junior": [
            "How would you design a pipeline to ingest data from multiple sources daily?",
            "Can you explain what Apache Airflow is used for?",
            "How do you handle schema changes in an existing data pipeline?",
            "What strategies do you use to ensure data quality in a pipeline?",
        ],
        "senior": [
            "How would you design a data platform to handle both batch and streaming data?",
            "Walk me through how you'd optimize a slow-running Spark job.",
            "How do you approach data partitioning strategy for a large warehouse table?",
        ],
    },
    "ai_engineer": {
        "fresher": [
            "What is the difference between supervised and unsupervised learning?",
            "Can you explain what overfitting means and how to prevent it?",
            "What is a neural network, in simple terms?",
            "What is the difference between AI, Machine Learning, and Deep Learning?",
        ],
        "junior": [
            "Explain what embeddings are and why they're used in NLP/GenAI applications.",
            "What is RAG (Retrieval-Augmented Generation) and when would you use it?",
            "How would you evaluate the performance of a classification model?",
            "What's the difference between fine-tuning and prompt engineering?",
        ],
        "senior": [
            "How would you design an architecture for a production-grade RAG system?",
            "How do you approach reducing hallucinations in an LLM-based application?",
            "Walk me through how you'd scale model inference for high traffic.",
        ],
    },
    "backend_developer": {
        "fresher": [
            "What is a REST API and what makes an API 'RESTful'?",
            "Can you explain what HTTP status codes 200, 400, and 500 mean?",
            "What is the difference between SQL and NoSQL databases?",
            "What is authentication and how is it different from authorization?",
        ],
        "junior": [
            "How would you design a database schema for an e-commerce order system?",
            "What is caching and where would you use it in a backend system?",
            "Explain how JWT-based authentication works.",
            "How do you handle database migrations in a production system?",
        ],
        "senior": [
            "How would you design a system to handle 10,000 requests per second?",
            "Walk me through your approach to designing microservices vs a monolith.",
            "How do you ensure data consistency across distributed services?",
        ],
    },
    "fullstack_python_developer": {
        "fresher": [
            "What is the difference between frontend and backend development?",
            "Can you explain how a browser and a server communicate over HTTP?",
            "What is state management in a frontend application?",
            "How would you connect a React frontend to a Python backend API?",
        ],
        "junior": [
            "How do you handle authentication across frontend and backend?",
            "What's your approach to structuring a full-stack project for scalability?",
            "How do you manage API error handling on the frontend?",
        ],
        "senior": [
            "How would you architect a full-stack app to support real-time features?",
            "What trade-offs do you consider between server-side and client-side rendering?",
        ],
    },
}

FALLBACK_CODING_QUESTIONS = {
    "fresher": "Write a Python function `is_palindrome(s)` that returns True if the given string is a palindrome, ignoring case. Please write your code in the editor below.",
    "junior": "Write a Python function `find_duplicates(nums)` that returns a list of all duplicate numbers in the input list, in O(n) time. Please write your code in the editor below.",
    "senior": "Design and implement a Python class `LRUCache` with `get(key)` and `put(key, value)` methods, supporting O(1) operations for a cache of fixed capacity. Please write your code in the editor below.",
}

FOLLOWUP_TEMPLATES = [
    "That's interesting — can you go a bit deeper into {topic}?",
    "Good. Can you tell me about a challenge you faced while working with {topic}?",
    "Okay, and how would you explain {topic} to someone less experienced?",
]


def _generate_with_fallback(category, level, skills, qa_history, force_coding):
    if force_coding:
        return {
            "question_text": FALLBACK_CODING_QUESTIONS.get(level, FALLBACK_CODING_QUESTIONS["junior"]),
            "question_type": "coding",
        }

    bank = FALLBACK_QUESTION_BANK.get(category, FALLBACK_QUESTION_BANK["python_developer"])
    pool = bank.get(level, bank.get("junior", []))

    already_asked = {qa["question"] for qa in qa_history}
    remaining = [q for q in pool if q not in already_asked]

    if remaining:
        question_text = random.choice(remaining)
    elif skills:
        # Ran out of bank questions - generate a generic skill-based follow-up.
        topic = random.choice(skills)
        question_text = random.choice(FOLLOWUP_TEMPLATES).format(topic=topic)
    else:
        question_text = "Can you tell me about a recent project you're proud of, and your specific role in it?"

    return {"question_text": question_text, "question_type": "verbal"}


def _review_code_fallback(code_text: str) -> str:
    lines = len(code_text.strip().splitlines())
    return f"Candidate submitted {lines} line(s) of code. (Automated review unavailable in offline mode.)"


def _generate_feedback_fallback(qa_history: list[dict]) -> dict:
    answered = [qa for qa in qa_history if qa["answer"].strip()]
    total = len(qa_history)
    completion_ratio = len(answered) / total if total else 0

    if completion_ratio >= 0.8:
        rating = 4
    elif completion_ratio >= 0.5:
        rating = 3
    else:
        rating = 2

    return {
        "rating": rating,
        "summary": (
            f"You answered {len(answered)} out of {total} questions during this session. "
            f"Overall communication was clear. This is an automated offline summary — "
            f"connect a live LLM (set ANTHROPIC_API_KEY) for detailed, personalized feedback."
        ),
        "strengths": "Participated actively and attempted most questions asked.",
        "improvements": "Try to elaborate more with concrete examples from your own project experience.",
    }
