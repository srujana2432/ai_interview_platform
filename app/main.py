from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import auth as auth_router
from app.routers import profile as profile_router
from app.routers import skills as skills_router
from app.routers import interview as interview_router
from app.dependencies import get_current_user
from app import models

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Interview Platform - API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # restrict this to your frontend origin in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(profile_router.router)
app.include_router(skills_router.router)
app.include_router(interview_router.router)


@app.get("/")
def root():
    return {"status": "ok", "service": "ai-interview-auth"}


@app.get("/me")
def me(current_user: models.User = Depends(get_current_user)):
    """Example protected route - confirms the JWT flow works end-to-end."""
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "is_verified": current_user.is_verified,
    }
