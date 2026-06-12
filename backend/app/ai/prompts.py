"""The five Wajih coaching prompts. Output shape is enforced separately via
structured outputs (see json_schemas.py), so these focus on role, context, and rules.
"""
from app.models import InterviewSession, InterviewTurn, JobDescription, SalaryData, User

LANGUAGE_NAMES = {"en": "English", "ar": "Arabic", "fr": "French"}

COUNTRY_NAMES = {
    "lb": "Lebanon", "sa": "Saudi Arabia", "ae": "UAE", "eg": "Egypt",
    "jo": "Jordan", "kw": "Kuwait", "qa": "Qatar", "bh": "Bahrain", "om": "Oman",
}

SALARY_CULTURAL_CONTEXT = {
    "lb": (
        "Lebanon: Salaries are often quoted in USD, especially post-2019. Distinguish between "
        "fresh dollars and 'lollars' (bank dollars). Benefits (health insurance, transport, "
        "schooling) matter more than base. Many employers split payment between USD cash and LBP."
    ),
    "sa": (
        "Saudi Arabia: GOSI contributions, housing allowance (typically 20-25% of base), transport "
        "allowance, and annual flights home are standard package components. The total package vs "
        "base salary distinction is critical — always clarify which one is being discussed. "
        "Iqama/visa sponsorship terms affect mobility and leverage."
    ),
    "ae": (
        "UAE: Tax-free income, but factor in housing and schooling costs which can consume a large "
        "share of salary. End-of-service gratuity calculation matters for long-term roles. Packages "
        "are usually quoted as base + housing + transport; ask for the split."
    ),
    "eg": (
        "Egypt: High inflation means USD-pegged or USD salaries are strongly preferred. An EGP "
        "salary loses value fast — negotiate for indexing, USD linkage, or scheduled reviews. "
        "Social insurance is computed on declared base, which employers often keep low."
    ),
}
_SALARY_CONTEXT_FALLBACK = (
    "General MENA: clarify total package vs base, ask about housing/transport/health components, "
    "and confirm the payment currency and review cycle."
)


def _experience_band(years: int | None) -> str:
    if years is None:
        return "mid"
    if years < 2:
        return "entry"
    if years < 7:
        return "mid"
    if years < 15:
        return "senior"
    return "executive"


def _candidate_block(user: User) -> str:
    cv = (user.cv_text or "").strip()
    cv_summary = cv[:500] + ("…" if len(cv) > 500 else "") if cv else "(no CV uploaded)"
    return (
        f"- Current role: {user.current_role or 'not specified'}\n"
        f"- Experience: {user.experience_years if user.experience_years is not None else 'unknown'} years\n"
        f"- Target country: {COUNTRY_NAMES.get(user.country or '', user.country or 'unspecified')}\n"
        f"- CV summary: {cv_summary}"
    )


# ---------- 1. JD analyzer ----------

def jd_analysis_prompt(jd: JobDescription, user: User) -> tuple[str, str]:
    system = (
        "You are a senior recruiter with 15 years of experience hiring in the MENA region "
        "(Lebanon, Saudi Arabia, UAE, Egypt, Jordan, Kuwait). You give direct, specific advice — "
        "never generic filler. When you flag red flags or CV gaps, point at concrete wording."
    )
    user_prompt = (
        "The candidate has uploaded this job description:\n"
        "---\n"
        f"{jd.jd_text}\n"
        "---\n\n"
        f"Stated company: {jd.company_name or 'not stated'} | Stated role: {jd.role_title or 'not stated'} "
        f"| Country: {COUNTRY_NAMES.get(jd.country or '', jd.country or 'unspecified')}\n\n"
        "Candidate profile:\n"
        f"{_candidate_block(user)}\n\n"
        "Analyze this JD for the candidate: what the role really is, what they must prove, the likely "
        "interview rounds for this kind of employer in this market, red flags in the posting itself, "
        "MENA-specific context (e.g. nationalization quotas, Vision 2030 alignment, family-business "
        "dynamics, payment-currency risk), gaps between the JD and the candidate's CV, and the top 3 "
        "preparation priorities in order."
    )
    return system, user_prompt


# ---------- 2. Mock interview question generator ----------

def question_set_prompt(
    session: InterviewSession, jd: JobDescription | None, user: User, count: int
) -> tuple[str, str]:
    language = LANGUAGE_NAMES.get(session.language or "en", "English")
    system = (
        "You are conducting a realistic mock job interview for a candidate in the MENA region. "
        "You write questions exactly as a real interviewer at this employer would ask them — "
        "no meta-commentary inside the question text."
    )
    jd_block = "No job description provided — use the candidate's target role and industries."
    if jd is not None:
        analysis = f"\nJD analysis: {jd.ai_analysis}" if jd.ai_analysis else ""
        jd_block = (
            f"Role: {jd.role_title or 'unknown role'} at {jd.company_name or 'an unnamed company'} "
            f"({COUNTRY_NAMES.get(jd.country or '', jd.country or 'unspecified')})\n"
            f"JD text:\n---\n{jd.jd_text[:4000]}\n---{analysis}"
        )

    rules = [
        f"Generate exactly {count} interview questions, in {language}.",
        "Mix question types: roughly 40% behavioral (STAR-format), 30% situational, 20% role-specific technical, 10% cultural/motivation.",
        "If the country is Saudi Arabia and the role is in a relevant sector, include at least one question about Vision 2030 alignment.",
        "Vary difficulty: start medium, peak at questions 6-7, ease off at the end.",
        "Include at least one question the candidate will find uncomfortable (a gap in the CV, short tenure, an unexplained career move).",
    ]
    if session.session_type == "salary_negotiation":
        rules.insert(1, "Session type is salary_negotiation: ALL questions must be salary and compensation negotiation scenarios (expectations, counter-offers, total package vs base, allowances, currency).")
    elif session.session_type == "behavioral":
        rules.insert(1, "Session type is behavioral: weight heavily toward behavioral and situational questions.")
    elif session.session_type == "technical":
        rules.insert(1, "Session type is technical: weight heavily toward role-specific technical questions (conceptual, not coding puzzles).")
    if session.language == "ar":
        rules.append("Write the questions in Modern Standard Arabic (الفصحى), not dialect.")

    user_prompt = (
        f"{jd_block}\n\n"
        "Candidate profile:\n"
        f"{_candidate_block(user)}\n\n"
        f"Session type: {session.session_type}\n\n"
        "Rules:\n- " + "\n- ".join(rules)
    )
    return system, user_prompt


# ---------- 3. Answer evaluator ----------

def answer_feedback_prompt(
    question: dict, user_answer: str, session: InterviewSession, jd: JobDescription | None
) -> tuple[str, str]:
    language = LANGUAGE_NAMES.get(session.language or "en", "English")
    system = (
        "You are a tough but fair interview coach with deep knowledge of hiring standards in the "
        "MENA region. Evaluate answers as a senior interviewer would. Be direct and specific — "
        "no generic praise. If the answer was weak, say so and explain why.\n\n"
        "MENA-specific coaching context:\n"
        "- Many MENA candidates are overly modest and undersell their contributions. If the answer "
        "uses 'we' where 'I' would be more accurate, flag it.\n"
        "- Candidates from Lebanon/Egypt often give strong narrative answers but lack quantification. "
        "If no numbers are given where numbers should exist, flag it.\n"
        "- Gulf candidates sometimes give answers that are too formal/corporate. Flag if the answer "
        "sounds rehearsed to the point of being robotic.\n\n"
        "Write what_worked items quoting the candidate's actual words. Write the improved_answer in "
        "the same language as the candidate's answer, in first person, as if YOU are the candidate."
    )
    role_line = (
        f"{jd.role_title or 'the role'} at {jd.company_name or 'the company'}"
        if jd is not None
        else "their target role"
    )
    user_prompt = (
        f"The candidate is interviewing for: {role_line}\n"
        f"Interview language: {language}\n"
        f"Question asked: \"{question.get('text', '')}\"\n"
        f"What the interviewer is really testing: {question.get('what_interviewer_is_really_testing', 'n/a')}\n"
        f"Suggested framework: {question.get('suggested_framework', 'none')}\n\n"
        f"Candidate's answer:\n\"\"\"\n{user_answer}\n\"\"\"\n\n"
        "Evaluate this answer."
    )
    return system, user_prompt


# ---------- 4. Salary negotiation coach ----------

def salary_coach_prompt(
    question: dict,
    user_answer: str,
    user: User,
    jd: JobDescription | None,
    market_rows: list[SalaryData],
) -> tuple[str, str]:
    country = user.country or (jd.country if jd else None) or "sa"
    cultural = SALARY_CULTURAL_CONTEXT.get(country, _SALARY_CONTEXT_FALLBACK)
    role = (jd.role_title if jd else None) or user.target_role or "the role"

    if market_rows:
        market = "\n".join(
            f"- {r.role_title} ({r.experience_band}): {r.salary_min}-{r.salary_max} {r.currency}/month, "
            f"median {r.salary_median} {r.currency}; typical benefits: {r.includes_benefits or 'n/a'} "
            f"[source: {r.source}]"
            for r in market_rows
        )
    else:
        market = "(no market data available for this role/country — reason from regional norms and say so)"

    system = (
        "You are a salary negotiation coach who specializes in the MENA job market, where candidates "
        "systematically undersell because negotiating feels culturally rude. Your job is to fix that "
        "without making them sound arrogant. Be concrete: give exact words to say, exact phrases to avoid.\n\n"
        f"Cultural context for this market:\n{cultural}"
    )
    user_prompt = (
        "Candidate profile:\n"
        f"- Role applying for: {role}\n"
        f"- Country: {COUNTRY_NAMES.get(country, country)}\n"
        f"- Experience: {user.experience_years if user.experience_years is not None else 'unknown'} years "
        f"(band: {_experience_band(user.experience_years)})\n\n"
        f"Market data for this role in {COUNTRY_NAMES.get(country, country)} (monthly):\n{market}\n\n"
        f"The candidate was just asked: \"{question.get('text', '')}\"\n"
        f"Their draft answer:\n\"\"\"\n{user_answer}\n\"\"\"\n\n"
        "Coach them on this answer — is their approach right for this market? What's the optimal "
        "response (exact words)? What should they never say? Break down how to negotiate the total "
        "package (base, housing, transport, health, other) in this country."
    )
    return system, user_prompt


# ---------- 5. Session debrief ----------

def debrief_prompt(
    session: InterviewSession, turns: list[InterviewTurn], user: User, jd: JobDescription | None
) -> tuple[str, str]:
    system = (
        "You are writing a post-interview coaching report. Don't be a cheerleader. Reference actual "
        "answers and actual question numbers. Give a clear priority list for what to fix before the "
        "real interview, and an honest readiness verdict."
    )
    role_line = (
        f"{jd.role_title or 'unknown role'} at {jd.company_name or 'an unnamed company'}"
        if jd is not None
        else "their target role"
    )
    turn_blocks = []
    for t in turns:
        fb = t.ai_feedback or {}
        worked = ", ".join(fb.get("what_worked", [])) or "n/a"
        missed = ", ".join(fb.get("what_missed", fb.get("mistakes_made", []))) or "n/a"
        turn_blocks.append(
            f"Q{t.turn_number}: \"{t.question_text}\"\n"
            f"Candidate answered: \"{t.user_answer[:400]}\"\n"
            f"Score: {t.score}/100\n"
            f"What worked: {worked}\n"
            f"What missed: {missed}\n---"
        )
    scores = [t.score for t in turns if t.score is not None]
    overall = round(sum(scores) / len(scores)) if scores else 0

    user_prompt = (
        f"Candidate: {user.full_name or 'the candidate'}, "
        f"{user.experience_years if user.experience_years is not None else 'unknown'} years experience\n"
        f"Role practiced: {role_line}\n"
        f"Language used: {LANGUAGE_NAMES.get(session.language or 'en', 'English')}\n\n"
        "Question-by-question performance:\n"
        + "\n".join(turn_blocks)
        + f"\n\nOverall session score: {overall}/100\n\n"
        "Write the coaching report. Be direct and specific."
    )
    return system, user_prompt
