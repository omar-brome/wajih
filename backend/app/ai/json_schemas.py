"""JSON Schemas enforced via the Claude API's structured outputs (output_config.format).

Property order matters for streaming UX: in ANSWER_FEEDBACK the coaching-critical
fields come first so the client can render them while the rest still streams.
"""

def _arr(item_schema: dict) -> dict:
    return {"type": "array", "items": item_schema}


_STR = {"type": "string"}
_NULLABLE_STR = {"type": ["string", "null"]}
_INT = {"type": "integer"}


JD_ANALYSIS = {
    "type": "object",
    "properties": {
        "role_summary": {**_STR, "description": "2 sentences: what this role actually does day-to-day"},
        "must_have_skills": _arr(_STR),
        "nice_to_have_skills": _arr(_STR),
        "likely_interview_rounds": _arr({
            "type": "object",
            "properties": {
                "round": {**_STR, "description": "e.g. 'HR screening'"},
                "format": {**_STR, "description": "e.g. 'Phone, 30 min'"},
                "likely_focus": _STR,
            },
            "required": ["round", "format", "likely_focus"],
            "additionalProperties": False,
        }),
        "red_flags": _arr({**_STR, "description": "things in the JD that suggest problems — vague scope, unrealistic requirements, etc."}),
        "mena_context": {**_STR, "description": "regional nuances, e.g. 'Saudi Aramco role; expect technical depth and Vision 2030 alignment questions'"},
        "cv_gaps": _arr({**_STR, "description": "things in the JD the candidate's CV doesn't address"}),
        "preparation_priorities": _arr({**_STR, "description": "top 3 things to focus on, in order"}),
    },
    "required": [
        "role_summary", "must_have_skills", "nice_to_have_skills", "likely_interview_rounds",
        "red_flags", "mena_context", "cv_gaps", "preparation_priorities",
    ],
    "additionalProperties": False,
}


QUESTION_SET = {
    "type": "object",
    "properties": {
        "questions": _arr({
            "type": "object",
            "properties": {
                "text": {**_STR, "description": "the question exactly as the interviewer would ask it"},
                "category": {"type": "string", "enum": ["behavioral", "technical", "situational", "cultural", "salary"]},
                "difficulty": {"type": "string", "enum": ["easy", "medium", "hard"]},
                "what_interviewer_is_really_testing": {**_STR, "description": "1 sentence"},
                "suggested_framework": {"type": "string", "enum": ["star", "carl", "soar", "none"]},
                "time_guidance_seconds": _INT,
            },
            "required": [
                "text", "category", "difficulty", "what_interviewer_is_really_testing",
                "suggested_framework", "time_guidance_seconds",
            ],
            "additionalProperties": False,
        }),
    },
    "required": ["questions"],
    "additionalProperties": False,
}


ANSWER_FEEDBACK = {
    "type": "object",
    "properties": {
        "score": {**_INT, "description": "0-100"},
        "score_rationale": {**_STR, "description": "one sentence explaining the score"},
        "coaching_note": {**_STR, "description": "the single most actionable thing to fix before the real interview"},
        "what_worked": _arr({**_STR, "description": "specific — quote the candidate's words"}),
        "what_missed": _arr({**_STR, "description": "specific gaps: missing quantification, weak situation setup, no clear result, etc."}),
        "improved_answer": {**_STR, "description": "a model answer in the same language as the candidate's answer, written in first person as if you are the candidate"},
        "cultural_note": {**_NULLABLE_STR, "description": "MENA-specific communication pattern to be aware of, or null"},
    },
    "required": [
        "score", "score_rationale", "coaching_note", "what_worked",
        "what_missed", "improved_answer", "cultural_note",
    ],
    "additionalProperties": False,
}


SALARY_COACH = {
    "type": "object",
    "properties": {
        "approach_rating": {"type": "string", "enum": ["strong", "adequate", "weak"]},
        "what_worked": _arr(_STR),
        "mistakes_made": _arr(_STR),
        "optimal_response": {**_STR, "description": "the exact words the candidate should say"},
        "negotiation_tactics": _arr({**_STR, "description": "specific tactics for this market/company"}),
        "never_say": _arr({**_STR, "description": "phrases that would hurt the candidate in this specific context"}),
        "total_package_breakdown": {
            "type": "object",
            "properties": {
                "base": _STR,
                "housing": _NULLABLE_STR,
                "transport": _NULLABLE_STR,
                "health": _NULLABLE_STR,
                "other": _NULLABLE_STR,
                "negotiation_note": _STR,
            },
            "required": ["base", "housing", "transport", "health", "other", "negotiation_note"],
            "additionalProperties": False,
        },
    },
    "required": [
        "approach_rating", "what_worked", "mistakes_made", "optimal_response",
        "negotiation_tactics", "never_say", "total_package_breakdown",
    ],
    "additionalProperties": False,
}


DEBRIEF = {
    "type": "object",
    "properties": {
        "headline": {**_STR, "description": "one honest sentence summing up interview readiness"},
        "overall_assessment": {**_STR, "description": "2-3 sentences, brutally honest"},
        "strongest_moment": {**_STR, "description": "specific question + what the candidate did well"},
        "weakest_moment": {**_STR, "description": "specific question + what failed and why"},
        "patterns": _arr({**_STR, "description": "recurring issues across multiple answers"}),
        "top_3_priorities": _arr({**_STR, "description": "the 3 most important things to fix, in order"}),
        "ready_for_interview": {"type": "string", "enum": ["yes", "almost", "not yet"]},
        "estimated_days_to_ready": {**_INT, "description": "honest estimate"},
    },
    "required": [
        "headline", "overall_assessment", "strongest_moment", "weakest_moment",
        "patterns", "top_3_priorities", "ready_for_interview", "estimated_days_to_ready",
    ],
    "additionalProperties": False,
}
