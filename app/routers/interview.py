import json
import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.dependencies import get_current_user
from app.question_engine import (
    generate_introduction_prompt,
    generate_next_question,
    should_ask_coding_question,
    review_code_submission,
    generate_final_feedback,
)

router = APIRouter(prefix="/interview", tags=["interview"])


# ---------------------------------------------------------------------------
# Create a new interview session
# ---------------------------------------------------------------------------
@router.post("/create", response_model=schemas.InterviewStateResponse)
def create_interview(
    payload: schemas.CreateInterviewRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=400, detail="Please complete your profile (category + experience) first.")

    skill_profile = db.query(models.SkillProfile).filter(models.SkillProfile.user_id == current_user.id).first()
    if not skill_profile:
        raise HTTPException(status_code=400, detail="Please select your skills or upload a resume first.")

    interview = models.Interview(
        user_id=current_user.id,
        duration_minutes=payload.duration_minutes,
        avatar_gender=payload.avatar_gender,
        status=models.InterviewStatus.IN_PROGRESS,
        category=profile.category,
        level=profile.level.value,
        skills_snapshot_json=skill_profile.skills_json,
        resume_summary_snapshot=skill_profile.resume_summary,
        started_at=datetime.datetime.utcnow(),
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    intro_text = generate_introduction_prompt(current_user.name, payload.avatar_gender)
    question = models.InterviewQuestion(
        interview_id=interview.id,
        question_text=intro_text,
        question_type=models.QuestionType.INTRODUCTION,
        order_index=0,
    )
    db.add(question)
    db.commit()
    db.refresh(question)

    return _build_state_response(interview, question)


# ---------------------------------------------------------------------------
# Submit a verbal / introduction answer -> get next question
# ---------------------------------------------------------------------------
@router.post("/{interview_id}/answer", response_model=schemas.InterviewStateResponse)
def submit_answer(
    interview_id: str,
    payload: schemas.SubmitAnswerRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    question = _get_unanswered_question(db, interview, payload.question_id)

    if question.question_type == models.QuestionType.CODING:
        raise HTTPException(status_code=400, detail="This question expects a code submission. Use /interview/{id}/code instead.")

    answer = models.InterviewAnswer(question_id=question.id, transcript_text=payload.transcript_text)
    db.add(answer)
    db.commit()

    return _advance_interview(db, interview)


# ---------------------------------------------------------------------------
# Submit code for a coding question -> get next question
# ---------------------------------------------------------------------------
@router.post("/{interview_id}/code", response_model=schemas.InterviewStateResponse)
def submit_code(
    interview_id: str,
    payload: schemas.SubmitCodeRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    question = _get_unanswered_question(db, interview, payload.question_id)

    if question.question_type != models.QuestionType.CODING:
        raise HTTPException(status_code=400, detail="This question does not expect a code submission.")

    ai_review = review_code_submission(question.question_text, payload.code_text, interview.level)

    submission = models.CodeSubmission(
        question_id=question.id,
        code_text=payload.code_text,
        language=payload.language,
        ai_review=ai_review,
    )
    db.add(submission)
    db.commit()

    return _advance_interview(db, interview)


# ---------------------------------------------------------------------------
# End interview manually (e.g. user quits early, or client-side timer forces end)
# ---------------------------------------------------------------------------
@router.post("/{interview_id}/end", response_model=schemas.FeedbackResponse)
def end_interview(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    return _finalize_interview(db, interview)


# ---------------------------------------------------------------------------
# Get current state (for reconnect / polling)
# ---------------------------------------------------------------------------
@router.get("/{interview_id}", response_model=schemas.InterviewStateResponse)
def get_interview_state(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    current_question = (
        db.query(models.InterviewQuestion)
        .filter(models.InterviewQuestion.interview_id == interview.id)
        .order_by(models.InterviewQuestion.order_index.desc())
        .first()
    )
    return _build_state_response(interview, current_question)


# ---------------------------------------------------------------------------
# Full transcript (used by dashboard)
# ---------------------------------------------------------------------------
@router.get("/{interview_id}/summary", response_model=schemas.InterviewSummaryResponse)
def get_interview_summary(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    questions = (
        db.query(models.InterviewQuestion)
        .filter(models.InterviewQuestion.interview_id == interview.id)
        .order_by(models.InterviewQuestion.order_index)
        .all()
    )

    transcript = []
    for q in questions:
        answer_text = q.answer.transcript_text if q.answer else None
        code_text = q.code_submission.code_text if q.code_submission else None
        transcript.append(
            schemas.TranscriptItem(
                order_index=q.order_index,
                question_type=q.question_type.value,
                question_text=q.question_text,
                answer_text=answer_text,
                code_text=code_text,
            )
        )

    return schemas.InterviewSummaryResponse(
        interview_id=interview.id,
        status=interview.status.value,
        category=interview.category,
        level=interview.level,
        duration_minutes=interview.duration_minutes,
        transcript=transcript,
    )


@router.get("/history/all", response_model=list[schemas.InterviewHistoryItem])
def get_interview_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """List all past interviews for the current user, newest first - powers the dashboard."""
    interviews = (
        db.query(models.Interview)
        .filter(models.Interview.user_id == current_user.id)
        .order_by(models.Interview.created_at.desc())
        .all()
    )
    result = []
    for interview in interviews:
        result.append(
            schemas.InterviewHistoryItem(
                interview_id=interview.id,
                status=interview.status.value,
                category=interview.category,
                level=interview.level,
                duration_minutes=interview.duration_minutes,
                created_at=interview.created_at.isoformat(),
                rating=interview.feedback.rating if interview.feedback else None,
            )
        )
    return result


@router.get("/{interview_id}/feedback", response_model=schemas.FeedbackResponse)
def get_feedback(
    interview_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    interview = _get_owned_interview(db, interview_id, current_user.id)
    if not interview.feedback:
        raise HTTPException(status_code=404, detail="Feedback not available yet. Please end the interview first.")
    return schemas.FeedbackResponse(
        interview_id=interview.id,
        rating=interview.feedback.rating,
        summary=interview.feedback.summary_text,
        strengths=interview.feedback.strengths,
        improvements=interview.feedback.improvements,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _get_owned_interview(db: Session, interview_id: str, user_id: str) -> models.Interview:
    interview = db.query(models.Interview).filter(models.Interview.id == interview_id).first()
    if not interview or interview.user_id != user_id:
        raise HTTPException(status_code=404, detail="Interview not found.")
    return interview


def _get_unanswered_question(db: Session, interview: models.Interview, question_id: str) -> models.InterviewQuestion:
    if interview.status == models.InterviewStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="This interview has already ended.")

    question = (
        db.query(models.InterviewQuestion)
        .filter(models.InterviewQuestion.id == question_id, models.InterviewQuestion.interview_id == interview.id)
        .first()
    )
    if not question:
        raise HTTPException(status_code=404, detail="Question not found in this interview.")
    if question.answer or question.code_submission:
        raise HTTPException(status_code=400, detail="This question has already been answered.")
    return question


def _build_qa_history(interview: models.Interview) -> list[dict]:
    history = []
    questions = sorted(interview.questions, key=lambda q: q.order_index)
    for q in questions:
        if q.answer:
            history.append({"question": q.question_text, "answer": q.answer.transcript_text, "type": q.question_type.value})
        elif q.code_submission:
            history.append({"question": q.question_text, "answer": q.code_submission.code_text, "type": "coding"})
    return history


def _minutes_elapsed(interview: models.Interview) -> float:
    if not interview.started_at:
        return 0.0
    delta = datetime.datetime.utcnow() - interview.started_at
    return delta.total_seconds() / 60.0


def _advance_interview(db: Session, interview: models.Interview) -> schemas.InterviewStateResponse:
    """Core loop step: decide whether time is up, and if not, generate + store the next question."""
    elapsed = _minutes_elapsed(interview)

    if elapsed >= interview.duration_minutes:
        interview.status = models.InterviewStatus.COMPLETED
        interview.ended_at = datetime.datetime.utcnow()
        db.commit()
        return _build_state_response(interview, None, complete=True)

    qa_history = _build_qa_history(interview)
    skills = json.loads(interview.skills_snapshot_json)
    force_coding = should_ask_coding_question(interview.level, qa_history, interview.category)

    next_q = generate_next_question(
        category=interview.category,
        level=interview.level,
        skills=skills,
        resume_summary=interview.resume_summary_snapshot,
        qa_history=qa_history,
        minutes_elapsed=elapsed,
        duration_minutes=interview.duration_minutes,
        force_coding=force_coding,
    )

    next_order_index = max((q.order_index for q in interview.questions), default=-1) + 1
    question = models.InterviewQuestion(
        interview_id=interview.id,
        question_text=next_q["question_text"],
        question_type=models.QuestionType.CODING if next_q["question_type"] == "coding" else models.QuestionType.VERBAL,
        order_index=next_order_index,
    )
    db.add(question)
    db.commit()
    db.refresh(question)

    return _build_state_response(interview, question)


def _finalize_interview(db: Session, interview: models.Interview) -> schemas.FeedbackResponse:
    if interview.status != models.InterviewStatus.COMPLETED:
        interview.status = models.InterviewStatus.COMPLETED
        interview.ended_at = datetime.datetime.utcnow()
        db.commit()

    if interview.feedback:
        fb = interview.feedback
        return schemas.FeedbackResponse(
            interview_id=interview.id, rating=fb.rating, summary=fb.summary_text,
            strengths=fb.strengths, improvements=fb.improvements,
        )

    qa_history = _build_qa_history(interview)
    code_reviews = [q.code_submission.ai_review for q in interview.questions if q.code_submission and q.code_submission.ai_review]

    result = generate_final_feedback(interview.category, interview.level, qa_history, code_reviews)

    feedback = models.InterviewFeedback(
        interview_id=interview.id,
        rating=result["rating"],
        summary_text=result["summary"],
        strengths=result.get("strengths", ""),
        improvements=result.get("improvements", ""),
    )
    db.add(feedback)
    db.commit()

    return schemas.FeedbackResponse(
        interview_id=interview.id, rating=feedback.rating, summary=feedback.summary_text,
        strengths=feedback.strengths, improvements=feedback.improvements,
    )


def _build_state_response(interview: models.Interview, question, complete: bool = False) -> schemas.InterviewStateResponse:
    elapsed = _minutes_elapsed(interview)
    remaining = max(0.0, interview.duration_minutes - elapsed)

    current_question = None
    if question and not complete:
        current_question = schemas.QuestionOut(
            question_id=question.id,
            question_text=question.question_text,
            question_type=question.question_type.value,
            order_index=question.order_index,
        )

    return schemas.InterviewStateResponse(
        interview_id=interview.id,
        status=interview.status.value,
        duration_minutes=interview.duration_minutes,
        avatar_gender=interview.avatar_gender.value if hasattr(interview.avatar_gender, "value") else interview.avatar_gender,
        minutes_elapsed=round(elapsed, 2),
        minutes_remaining=round(remaining, 2),
        current_question=current_question,
        interview_complete=complete,
    )