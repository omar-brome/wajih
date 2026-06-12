"""Idempotent seed: question bank, public MENA job descriptions, salary estimates.

Run with: python -m app.seed
Skips any dataset whose table already has rows, so it's safe in the container entrypoint.
"""
import asyncio
import json
from pathlib import Path

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import JobDescription, Question, SalaryData

SEED_DIR = Path(__file__).parent / "seed_data"

QUESTION_FILES = [
    "questions_behavioral_situational.json",
    "questions_technical_salary.json",
    "questions_cultural_company.json",
]


def _load(name: str) -> list[dict]:
    path = SEED_DIR / name
    if not path.exists():
        print(f"  ! {name} missing — skipped")
        return []
    return json.loads(path.read_text(encoding="utf-8"))


async def seed() -> None:
    async with SessionLocal() as db:
        if (await db.scalar(select(func.count(Question.id)))) == 0:
            total = 0
            for filename in QUESTION_FILES:
                rows = _load(filename)
                db.add_all(
                    Question(
                        text_en=r["text_en"],
                        text_ar=r.get("text_ar"),
                        text_fr=r.get("text_fr"),
                        category=r["category"],
                        difficulty=r["difficulty"],
                        industries=r.get("industries", []),
                        companies=r.get("companies", []),
                        is_mena_specific=r.get("is_mena_specific", False),
                        framework=r.get("framework"),
                    )
                    for r in rows
                )
                total += len(rows)
            print(f"  + {total} questions")
        else:
            print("  = questions already seeded")

        if (await db.scalar(select(func.count(JobDescription.id)))) == 0:
            jds = _load("job_descriptions.json")
            db.add_all(
                JobDescription(
                    company_name=r["company_name"],
                    role_title=r["role_title"],
                    jd_text=r["jd_text"],
                    country=r["country"],
                    industry=r.get("industry"),
                    is_public=True,
                )
                for r in jds
            )
            print(f"  + {len(jds)} job descriptions")
        else:
            print("  = job descriptions already seeded")

        if (await db.scalar(select(func.count(SalaryData.id)))) == 0:
            rows = _load("salary_data.json")
            db.add_all(
                SalaryData(
                    role_title=r["role_title"],
                    industry=r.get("industry"),
                    country=r["country"],
                    experience_band=r["experience_band"],
                    currency=r["currency"],
                    salary_min=r["salary_min"],
                    salary_max=r["salary_max"],
                    salary_median=r["salary_median"],
                    includes_benefits=r.get("includes_benefits"),
                    source=r.get("source", "seed_estimate"),
                )
                for r in rows
            )
            print(f"  + {len(rows)} salary rows")
        else:
            print("  = salary data already seeded")

        await db.commit()
    print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
