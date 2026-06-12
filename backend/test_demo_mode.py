"""Verifies demo-mode AI payloads against their schemas (run without ANTHROPIC_API_KEY set)."""
import asyncio
import json

from app.ai import json_schemas
from app.ai.client import DEMO_MODE, complete_json, stream_json

TRIPLE = '"""'


def check(name: str, schema: dict, payload: dict) -> None:
    missing = set(schema["required"]) - set(payload)
    extra = set(payload) - set(schema["properties"])
    assert not missing and not extra, (name, missing, extra)
    print(f"{name}: OK ({len(payload)} fields)")


async def collect_stream(prompt: str, schema: dict):
    deltas, final = [], None
    async for kind, payload in stream_json(system="s", prompt=prompt, schema=schema):
        if kind == "delta":
            deltas.append(payload)
        else:
            final = payload
    assert json.loads("".join(deltas)) == final, "deltas must concatenate to the final payload"
    return final


async def main() -> None:
    assert DEMO_MODE, "demo mode should be active (no key in this shell)"

    jd = await complete_json(
        system="s",
        prompt="Stated company: Aramco | Stated role: Process Engineer | Country: Saudi Arabia\n(no CV uploaded)",
        schema=json_schemas.JD_ANALYSIS,
    )
    check("JD_ANALYSIS", json_schemas.JD_ANALYSIS, jd)
    assert "Aramco" in jd["mena_context"]

    qs_en = await complete_json(system="s", prompt="Generate exactly 8 interview questions", schema=json_schemas.QUESTION_SET)
    qs_ar = await complete_json(system="s", prompt="Generate exactly 10 in Modern Standard Arabic (الفصحى)", schema=json_schemas.QUESTION_SET)
    qs_sal = await complete_json(system="s", prompt="Generate exactly 6 — ALL questions must be salary and compensation negotiation scenarios", schema=json_schemas.QUESTION_SET)
    assert len(qs_en["questions"]) == 8 and len(qs_ar["questions"]) == 10 and len(qs_sal["questions"]) == 6
    assert all(q["category"] == "salary" for q in qs_sal["questions"])
    assert any("؀" <= ch <= "ۿ" for ch in qs_ar["questions"][0]["text"])
    for q in qs_en["questions"] + qs_ar["questions"] + qs_sal["questions"]:
        assert q["difficulty"] in {"easy", "medium", "hard"} and q["suggested_framework"] in {"star", "carl", "soar", "none"}
    print("QUESTION_SET: OK (en=8, ar=10, salary=6)")

    fb = await collect_stream(
        f"Candidate answer:\n{TRIPLE}\nIn my last role we improved the reporting process a lot\n{TRIPLE}",
        json_schemas.ANSWER_FEEDBACK,
    )
    check("ANSWER_FEEDBACK (streamed)", json_schemas.ANSWER_FEEDBACK, fb)
    assert "In my last role we" in fb["what_worked"][0], "must quote the candidate's words"

    fb_ar = await collect_stream(
        f"Candidate answer:\n{TRIPLE}\nفي وظيفتي السابقة قمنا بتحسين عملية التقارير\n{TRIPLE}",
        json_schemas.ANSWER_FEEDBACK,
    )
    assert any("؀" <= ch <= "ۿ" for ch in fb_ar["improved_answer"])
    print("ANSWER_FEEDBACK arabic variant: OK")

    sal = await complete_json(system="s", prompt="Country: Saudi Arabia", schema=json_schemas.SALARY_COACH)
    check("SALARY_COACH", json_schemas.SALARY_COACH, sal)
    check("SALARY_COACH.package", json_schemas.SALARY_COACH["properties"]["total_package_breakdown"], sal["total_package_breakdown"])

    deb_en = await complete_json(system="s", prompt="Language used: English", schema=json_schemas.DEBRIEF)
    deb_ar = await complete_json(system="s", prompt="Language used: Arabic", schema=json_schemas.DEBRIEF)
    check("DEBRIEF", json_schemas.DEBRIEF, deb_en)
    assert deb_ar["headline"] != deb_en["headline"] and deb_en["ready_for_interview"] in {"yes", "almost", "not yet"}
    print("DEBRIEF arabic variant: OK")

    print("ALL DEMO PATHS VERIFIED")


if __name__ == "__main__":
    asyncio.run(main())
