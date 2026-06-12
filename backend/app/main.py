from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, jd, progress, questions, salary, sessions

app = FastAPI(
    title="Wajih API",
    description="Bilingual (Arabic/English) interview prep for the MENA job market",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(jd.router)
app.include_router(sessions.router)
app.include_router(salary.router)
app.include_router(progress.router)
app.include_router(questions.router)


@app.get("/health", tags=["health"])
async def health() -> dict:
    from app.ai.client import DEMO_MODE

    return {"status": "ok", "ai": "demo" if DEMO_MODE else "live", "model": settings.anthropic_model}
