"""
Resume parsing.

Two stages:
1. Text extraction from PDF / DOCX (pure Python, no external API needed).
2. Skill detection: keyword-matches the extracted text against the skill
   taxonomy (app/skill_taxonomy.py) - this works fully offline.

`summarize_resume_with_llm()` is where a real LLM call (Claude API) plugs in
for a smarter, natural-language resume summary + experience estimate. It's
stubbed with a rule-based fallback so this module works end-to-end without
needing an API key configured. Set ANTHROPIC_API_KEY in the environment to
enable the real LLM path once you're ready to wire it in.
"""
import io
import os
import re

import pdfplumber
import docx


def extract_text_from_pdf(file_bytes: bytes) -> str:
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs if p.text)


def extract_text(filename: str, file_bytes: bytes) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    if lower.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    raise ValueError("Unsupported resume format. Please upload a .pdf or .docx file.")


def detect_skills(resume_text: str, all_skills: list[str]) -> list[str]:
    """Case-insensitive whole-word(ish) matching of taxonomy skills in resume text."""
    found = []
    text_lower = resume_text.lower()
    for skill in all_skills:
        # Handle skills with parentheses/slashes (e.g. "MongoDB (NoSQL)") by matching the core term
        core_term = re.split(r"[\/(]", skill)[0].strip().lower()
        if not core_term:
            continue
        pattern = r"(?<![a-z0-9])" + re.escape(core_term) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def guess_years_experience(resume_text: str) -> int | None:
    """Best-effort regex guess of years of experience mentioned in the resume."""
    match = re.search(r"(\d+)\+?\s*years?\s*(of)?\s*experience", resume_text, re.IGNORECASE)
    if match:
        try:
            return int(match.group(1))
        except ValueError:
            return None
    return None


def summarize_resume_with_llm(resume_text: str) -> str:
    """
    Placeholder for an LLM-generated resume summary.
    Falls back to a simple heuristic summary when no API key is configured.
    Swap this out for a real Claude API call (with ANTHROPIC_API_KEY set)
    to get a much richer summary used later by the interview question-engine.
    """
    if os.getenv("ANTHROPIC_API_KEY"):
        # Real LLM call would go here in production:
        #   from anthropic import Anthropic
        #   client = Anthropic()
        #   response = client.messages.create(
        #       model="claude-sonnet-4-6",
        #       max_tokens=300,
        #       messages=[{"role": "user", "content": f"Summarize this resume in 3 sentences for an interviewer:\n\n{resume_text[:6000]}"}],
        #   )
        #   return response.content[0].text
        pass

    snippet = resume_text.strip().replace("\n", " ")
    return snippet[:400] + ("..." if len(snippet) > 400 else "")
