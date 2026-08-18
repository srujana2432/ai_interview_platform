import json

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.dependencies import get_current_user
from app.skill_taxonomy import get_taxonomy_for_category, get_all_skills_flat
from app.resume_utils import extract_text, detect_skills, summarize_resume_with_llm
from app.file_storage import save_file

router = APIRouter(prefix="/skills", tags=["skills"])

MAX_RESUME_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB


def _require_profile(db: Session, user_id: str) -> models.Profile:
    profile = db.query(models.Profile).filter(models.Profile.user_id == user_id).first()
    if not profile:
        raise HTTPException(
            status_code=400,
            detail="Please select your category and experience before choosing skills.",
        )
    return profile


@router.get("/taxonomy", response_model=schemas.SkillTaxonomyResponse)
def get_taxonomy(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Returns the skill checklist for the current user's selected category."""
    profile = _require_profile(db, current_user.id)
    sections = get_taxonomy_for_category(profile.category)
    return schemas.SkillTaxonomyResponse(category=profile.category, sections=sections)


@router.post("/manual", response_model=schemas.SkillProfileResponse)
def save_manual_skills(
    payload: schemas.ManualSkillsRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _require_profile(db, current_user.id)

    skill_profile = db.query(models.SkillProfile).filter(
        models.SkillProfile.user_id == current_user.id
    ).first()

    skills_json = json.dumps(payload.skills)

    if skill_profile:
        skill_profile.source = models.SkillSource.MANUAL
        skill_profile.skills_json = skills_json
        skill_profile.resume_filename = None
        skill_profile.resume_url = None
        skill_profile.resume_summary = None
    else:
        skill_profile = models.SkillProfile(
            user_id=current_user.id,
            source=models.SkillSource.MANUAL,
            skills_json=skills_json,
        )
        db.add(skill_profile)

    db.commit()
    db.refresh(skill_profile)

    return schemas.SkillProfileResponse(
        source=skill_profile.source.value,
        skills=json.loads(skill_profile.skills_json),
    )


@router.post("/resume", response_model=schemas.SkillProfileResponse)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    _require_profile(db, current_user.id)

    if not (file.filename.lower().endswith(".pdf") or file.filename.lower().endswith(".docx")):
        raise HTTPException(status_code=400, detail="Only .pdf or .docx resumes are supported.")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_RESUME_SIZE_BYTES:
        raise HTTPException(status_code=400, detail="Resume file is too large (max 5 MB).")

    try:
        resume_text = extract_text(file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not resume_text.strip():
        raise HTTPException(status_code=400, detail="Could not extract any text from this resume. Please try a different file.")

    detected_skills = detect_skills(resume_text, get_all_skills_flat())
    summary = summarize_resume_with_llm(resume_text)
    stored_path = save_file(current_user.id, file.filename, file_bytes)

    skill_profile = db.query(models.SkillProfile).filter(
        models.SkillProfile.user_id == current_user.id
    ).first()

    skills_json = json.dumps(detected_skills)

    if skill_profile:
        skill_profile.source = models.SkillSource.RESUME
        skill_profile.skills_json = skills_json
        skill_profile.resume_filename = file.filename
        skill_profile.resume_url = stored_path
        skill_profile.resume_summary = summary
    else:
        skill_profile = models.SkillProfile(
            user_id=current_user.id,
            source=models.SkillSource.RESUME,
            skills_json=skills_json,
            resume_filename=file.filename,
            resume_url=stored_path,
            resume_summary=summary,
        )
        db.add(skill_profile)

    db.commit()
    db.refresh(skill_profile)

    return schemas.SkillProfileResponse(
        source=skill_profile.source.value,
        skills=json.loads(skill_profile.skills_json),
        resume_filename=skill_profile.resume_filename,
        resume_summary=skill_profile.resume_summary,
    )


@router.get("/me", response_model=schemas.SkillProfileResponse)
def get_my_skills(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    skill_profile = db.query(models.SkillProfile).filter(
        models.SkillProfile.user_id == current_user.id
    ).first()
    if not skill_profile:
        raise HTTPException(status_code=404, detail="No skills selected yet.")

    return schemas.SkillProfileResponse(
        source=skill_profile.source.value,
        skills=json.loads(skill_profile.skills_json),
        resume_filename=skill_profile.resume_filename,
        resume_summary=skill_profile.resume_summary,
    )
