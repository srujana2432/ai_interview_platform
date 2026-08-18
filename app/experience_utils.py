from app.models import ExperienceLevel


def compute_experience_level(years: int) -> ExperienceLevel:
    """
    0        -> Fresher
    1 - 3    -> Junior
    4+       -> Senior
    """
    if years <= 0:
        return ExperienceLevel.FRESHER
    if 1 <= years <= 3:
        return ExperienceLevel.JUNIOR
    return ExperienceLevel.SENIOR
