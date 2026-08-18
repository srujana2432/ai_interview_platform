from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.dependencies import get_current_user
from app.experience_utils import compute_experience_level
from app.skill_taxonomy import CATEGORIES

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/categories")
def list_categories():
    """Returns the category options to show on the onboarding screen."""
    return [{"value": key, "label": label} for key, label in CATEGORIES.items()]


@router.post("/category-experience", response_model=schemas.ProfileResponse)
def set_category_experience(
    payload: schemas.ProfileRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    level = compute_experience_level(payload.years_experience)

    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    if profile:
        profile.category = payload.category
        profile.years_experience = payload.years_experience
        profile.level = level
    else:
        profile = models.Profile(
            user_id=current_user.id,
            category=payload.category,
            years_experience=payload.years_experience,
            level=level,
        )
        db.add(profile)

    db.commit()
    db.refresh(profile)

    return schemas.ProfileResponse(
        category=profile.category,
        category_label=CATEGORIES.get(profile.category, profile.category),
        years_experience=profile.years_experience,
        level=profile.level.value,
    )


@router.get("/me", response_model=schemas.ProfileResponse)
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    profile = db.query(models.Profile).filter(models.Profile.user_id == current_user.id).first()
    if not profile:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Profile not set up yet. Please select category and experience first.")

    return schemas.ProfileResponse(
        category=profile.category,
        category_label=CATEGORIES.get(profile.category, profile.category),
        years_experience=profile.years_experience,
        level=profile.level.value,
    )
