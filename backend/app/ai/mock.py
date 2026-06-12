"""Canned, schema-valid responses for demo mode — the app runs without an API key.

Realistic enough for screenshots and UI demos, but static coaching theater:
real evaluation needs a real ANTHROPIC_API_KEY. Dispatch is by schema object
identity, parameterized lightly from the prompt text (question count, language,
the candidate's own words) so the flows feel live.
"""
import re

from app.ai import json_schemas

_ARABIC_CHARS = re.compile(r"[؀-ۿ]")


def _search(pattern: str, text: str, default: str = "") -> str:
    match = re.search(pattern, text, re.DOTALL)
    return match.group(1).strip() if match else default


def mock_response(schema: dict, prompt: str) -> dict:
    if schema is json_schemas.JD_ANALYSIS:
        return _jd_analysis(prompt)
    if schema is json_schemas.QUESTION_SET:
        return _question_set(prompt)
    if schema is json_schemas.ANSWER_FEEDBACK:
        return _answer_feedback(prompt)
    if schema is json_schemas.SALARY_COACH:
        return _salary_coach(prompt)
    if schema is json_schemas.DEBRIEF:
        return _debrief(prompt)
    raise ValueError("No demo payload registered for this schema")


# ---------- 1. JD analysis ----------

def _jd_analysis(prompt: str) -> dict:
    company = _search(r"Stated company: (.+?) \|", prompt, "this employer")
    if company == "not stated":
        company = "this employer"
    role = _search(r"Stated role: (.+?) \|", prompt, "this role")
    if role == "not stated":
        role = "this role"
    no_cv = "(no CV uploaded)" in prompt
    return {
        "role_summary": (
            f"Day-to-day, {role} at {company} is less about the title and more about owning a "
            "number: you will run recurring deliverables, coordinate across at least two "
            "departments, and answer directly to a manager who reports your output upward."
        ),
        "must_have_skills": [
            "3+ years of directly relevant experience",
            "Stakeholder management across departments",
            "Reporting and presentation skills (English)",
            "Hands-on proficiency with the core tools named in the JD",
        ],
        "nice_to_have_skills": [
            "Professional working Arabic",
            "Experience in a regional (GCC/Levant) market",
            "A recognized certification in the field",
        ],
        "likely_interview_rounds": [
            {"round": "HR screening", "format": "Phone, 30 min", "likely_focus": "Salary expectations, notice period, visa/relocation status"},
            {"round": "Hiring manager", "format": "In person or video, 60 min", "likely_focus": "Behavioral depth — they will probe whether your achievements were yours or your team's"},
            {"round": "Technical / case", "format": "Panel, 45-60 min", "likely_focus": "A realistic scenario from their actual backlog"},
            {"round": "Final + offer discussion", "format": "Senior leadership, 30 min", "likely_focus": "Culture fit, commitment, and the total package conversation"},
        ],
        "red_flags": [
            "The responsibilities span what is normally two or three separate jobs — clarify scope and team size in round one.",
            "No mention of who you report to; in family-owned regional groups this often means dotted lines to ownership.",
        ],
        "mena_context": (
            f"{company} hires through referrals more than postings — if you got this interview through "
            "a connection, expect them to assume less preparation from you, and surprise them. Expect at "
            "least one question testing long-term commitment to the country and market."
        ),
        "cv_gaps": (
            ["Upload your CV in onboarding so the analyzer can map real gaps — this is sample demo output."]
            if no_cv
            else [
                "Your CV describes responsibilities but not quantified results — the JD asks for impact, give numbers.",
                "Two keywords from the JD's requirements section don't appear anywhere in your CV.",
                "Your most recent tenure is short and unexplained — prepare a one-line answer before they ask.",
            ]
        ),
        "preparation_priorities": [
            "Prepare three STAR stories with numbers in the Result step — quantification is your weakest signal.",
            "Research the employer's current strategy and have one informed question about it.",
            "Decide your salary range before round one — HR asks early in this market.",
        ],
    }


# ---------- 2. Question set ----------

_QUESTIONS_EN = [
    {"text": "Tell me about a time you took ownership of a problem that wasn't officially yours. What did you do, and what was the result?", "category": "behavioral", "difficulty": "medium", "what_interviewer_is_really_testing": "Initiative and whether you act without being told.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "Describe a disagreement you had with someone senior to you. How did you raise it, and how was it resolved?", "category": "behavioral", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you can challenge hierarchy respectfully — critical in this market.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "You're two days from a deadline and you discover a quality issue that would take a week to fix properly. The client is expecting delivery. What do you do?", "category": "situational", "difficulty": "medium", "what_interviewer_is_really_testing": "Judgment under pressure and how you communicate bad news.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "Walk me through how you would approach the core responsibility of this role in your first 90 days.", "category": "technical", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you have a method, not just experience.", "suggested_framework": "none", "time_guidance_seconds": 150},
    {"text": "Tell me about your biggest professional failure. What changed in how you work because of it?", "category": "behavioral", "difficulty": "hard", "what_interviewer_is_really_testing": "Self-awareness — and whether you pick a real failure or a disguised humble-brag.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "Two managers give you conflicting priorities for the same week and both insist theirs comes first. Walk me through exactly what you would do.", "category": "situational", "difficulty": "hard", "what_interviewer_is_really_testing": "Navigating authority and ambiguity without escalating a turf war.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "Give me one achievement from your current role with a specific number attached to it — revenue, time saved, error rate, anything measurable.", "category": "behavioral", "difficulty": "hard", "what_interviewer_is_really_testing": "Whether your impact is real and measured, or narrated.", "suggested_framework": "star", "time_guidance_seconds": 90},
    {"text": "Why this company, and why this market — and where do you see yourself in five years if we hire you?", "category": "cultural", "difficulty": "medium", "what_interviewer_is_really_testing": "Commitment — they are pricing the risk that you leave in a year.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "A colleague senior to you makes an error in a deliverable going to a client today. They haven't noticed. What do you do?", "category": "situational", "difficulty": "medium", "what_interviewer_is_really_testing": "Integrity and tact in a face-saving culture.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "Tell me about a time you had to learn something completely new under time pressure. How did you approach it?", "category": "behavioral", "difficulty": "easy", "what_interviewer_is_really_testing": "Learning speed and honesty about what you didn't know.", "suggested_framework": "carl", "time_guidance_seconds": 120},
    {"text": "Explain the most complex thing you've worked on to me as if I were a non-specialist board member, in under two minutes.", "category": "technical", "difficulty": "hard", "what_interviewer_is_really_testing": "Communication altitude — can you brief leadership?", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "What are your salary expectations for this role?", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you know your market value and can hold a number without apologizing.", "suggested_framework": "none", "time_guidance_seconds": 90},
]

_QUESTIONS_AR = [
    {"text": "حدّثني عن موقف تولّيت فيه مسؤولية مشكلة لم تكن ضمن مهامك الرسمية. ماذا فعلت وما النتيجة؟", "category": "behavioral", "difficulty": "medium", "what_interviewer_is_really_testing": "روح المبادرة والتصرّف دون انتظار التعليمات.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "صف لي خلافًا مهنيًا حصل بينك وبين شخص أعلى منك منصبًا. كيف طرحت وجهة نظرك وكيف انتهى الأمر؟", "category": "behavioral", "difficulty": "medium", "what_interviewer_is_really_testing": "القدرة على مخالفة الرأي مع احترام التسلسل الإداري.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "يفصلك يومان عن موعد التسليم وتكتشف خللًا في الجودة يحتاج إصلاحه أسبوعًا كاملًا، والعميل ينتظر. ماذا تفعل؟", "category": "situational", "difficulty": "medium", "what_interviewer_is_really_testing": "الحكم السليم تحت الضغط وطريقة إيصال الأخبار السيئة.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "اشرح لي كيف ستتعامل مع المسؤولية الأساسية لهذه الوظيفة خلال أول تسعين يومًا.", "category": "technical", "difficulty": "medium", "what_interviewer_is_really_testing": "هل لديك منهجية عمل أم خبرة سردية فقط.", "suggested_framework": "none", "time_guidance_seconds": 150},
    {"text": "حدّثني عن أكبر إخفاق مهني مررت به. ما الذي تغيّر في طريقة عملك بسببه؟", "category": "behavioral", "difficulty": "hard", "what_interviewer_is_really_testing": "الوعي الذاتي، وهل تختار إخفاقًا حقيقيًا أم تفاخرًا مقنّعًا.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "كلّفك مديران بأولويتين متعارضتين في الأسبوع نفسه وكلاهما يصرّ على أن مهمته أولًا. ما الذي ستفعله بالضبط؟", "category": "situational", "difficulty": "hard", "what_interviewer_is_really_testing": "التعامل مع تعارض الصلاحيات دون افتعال صراع.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "أعطني إنجازًا واحدًا من وظيفتك الحالية مرفقًا برقم محدد — إيراد، وقت موفَّر، نسبة خطأ، أي شيء قابل للقياس.", "category": "behavioral", "difficulty": "hard", "what_interviewer_is_really_testing": "هل أثرك مقاس فعلًا أم مرويّ فقط.", "suggested_framework": "star", "time_guidance_seconds": 90},
    {"text": "لماذا هذه الشركة تحديدًا ولماذا هذا السوق؟ وأين ترى نفسك بعد خمس سنوات إذا وظّفناك؟", "category": "cultural", "difficulty": "medium", "what_interviewer_is_really_testing": "الالتزام طويل الأمد — إنهم يقيسون خطر مغادرتك بعد سنة.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "زميل أعلى منك منصبًا ارتكب خطأ في تقرير سيُرسل إلى العميل اليوم ولم ينتبه له. ماذا تفعل؟", "category": "situational", "difficulty": "medium", "what_interviewer_is_really_testing": "النزاهة واللباقة في ثقافة تحفظ ماء الوجه.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "حدّثني عن مرة اضطررت فيها لتعلّم شيء جديد كليًا تحت ضغط الوقت. كيف تعاملت مع الأمر؟", "category": "behavioral", "difficulty": "easy", "what_interviewer_is_really_testing": "سرعة التعلّم والصدق بشأن ما كنت تجهله.", "suggested_framework": "carl", "time_guidance_seconds": 120},
    {"text": "اشرح لي أعقد مشروع عملت عليه كأنني عضو مجلس إدارة غير متخصص، في أقل من دقيقتين.", "category": "technical", "difficulty": "hard", "what_interviewer_is_really_testing": "القدرة على إيجاز المعقّد لمستوى القيادة.", "suggested_framework": "none", "time_guidance_seconds": 120},
    {"text": "ما توقعاتك للراتب في هذه الوظيفة؟", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "هل تعرف قيمتك السوقية وتستطيع ذكر رقم دون اعتذار.", "suggested_framework": "none", "time_guidance_seconds": 90},
]

_SALARY_QUESTIONS_EN = [
    {"text": "What are your salary expectations for this role?", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you anchor with a researched range or undersell immediately.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "Your current salary is below what you're asking for. Why should we pay you significantly more than you earn today?", "category": "salary", "difficulty": "hard", "what_interviewer_is_really_testing": "Whether you justify value with results or apologize for ambition.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "We can't reach the number you mentioned. Would you accept 15% less to join us?", "category": "salary", "difficulty": "hard", "what_interviewer_is_really_testing": "Whether you fold instantly or negotiate the total package.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "How do you weigh base salary against allowances — housing, transport, schooling — if the total is the same?", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you understand how packages are actually structured in this market.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "Do you have other offers on the table right now? What would make you choose us?", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "Leverage handling — honesty without giving away your position.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "The base is fixed by our salary grid. What else would you want us to improve in the offer?", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "Whether you know what's negotiable beyond base in this market.", "suggested_framework": "none", "time_guidance_seconds": 90},
]

_SALARY_QUESTIONS_AR = [
    {"text": "ما توقعاتك للراتب في هذه الوظيفة؟", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "هل تطرح نطاقًا مدروسًا أم تبخس قيمتك فورًا.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "راتبك الحالي أقل مما تطلبه الآن. لماذا ندفع لك أكثر بكثير مما تتقاضاه اليوم؟", "category": "salary", "difficulty": "hard", "what_interviewer_is_really_testing": "هل تبرر القيمة بالنتائج أم تعتذر عن طموحك.", "suggested_framework": "star", "time_guidance_seconds": 120},
    {"text": "لا نستطيع الوصول إلى الرقم الذي ذكرته. هل تقبل أقل بنسبة ١٥٪ للانضمام إلينا؟", "category": "salary", "difficulty": "hard", "what_interviewer_is_really_testing": "هل تتنازل فورًا أم تفاوض على الحزمة الكاملة.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "كيف توازن بين الراتب الأساسي والبدلات — سكن ونقل ومدارس — إذا كان المجموع واحدًا؟", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "فهمك لطريقة بناء حزم الرواتب في هذا السوق.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "هل لديك عروض أخرى الآن؟ وما الذي يجعلك تختارنا؟", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "إدارة أوراق التفاوض بصدق دون كشف موقفك.", "suggested_framework": "none", "time_guidance_seconds": 90},
    {"text": "الراتب الأساسي محدد بسلّم الرواتب لدينا. ما الذي تريد تحسينه في العرض غير ذلك؟", "category": "salary", "difficulty": "medium", "what_interviewer_is_really_testing": "معرفتك بما يقبل التفاوض خارج الراتب الأساسي.", "suggested_framework": "none", "time_guidance_seconds": 90},
]


def _question_set(prompt: str) -> dict:
    count = int(_search(r"Generate exactly (\d+)", prompt, "8"))
    arabic = "الفصحى" in prompt
    salary_only = "ALL questions must be salary" in prompt
    if salary_only:
        base = _SALARY_QUESTIONS_AR if arabic else _SALARY_QUESTIONS_EN
    else:
        base = _QUESTIONS_AR if arabic else _QUESTIONS_EN
    questions = [base[i % len(base)] for i in range(count)]
    return {"questions": questions}


# ---------- 3. Answer feedback ----------

def _answer_feedback(prompt: str) -> dict:
    answer = _search(r'"""\s*(.+?)\s*"""', prompt)
    quote = " ".join(answer.split()[:8])
    if _ARABIC_CHARS.search(answer):
        return {
            "score": 68,
            "score_rationale": "بداية قوية وسياق واضح، لكن الإجابة بلا أرقام والنتيجة النهائية غير محسومة.",
            "coaching_note": "قبل المقابلة الحقيقية: أضف رقمًا واحدًا على الأقل إلى نتيجة قصتك — نسبة، مبلغ، أو مدة. الإجابة بلا قياس تُنسى.",
            "what_worked": [
                f"افتتاحية مباشرة تدخل في الموضوع: «{quote}…»",
                "تسلسل منطقي واضح من المشكلة إلى التصرف.",
            ],
            "what_missed": [
                "لا يوجد أي رقم يقيس الأثر — كم وفّرت؟ كم استغرق؟ ما النسبة؟",
                "استخدمت «قمنا» في موضعين كان الفعل فيهما فعلك أنت — انسب إنجازك لنفسك.",
                "النتيجة النهائية ذُكرت عرضًا في جملة واحدة بينما هي أهم جزء في الإجابة.",
            ],
            "improved_answer": "في وظيفتي السابقة، لاحظت أن عملية إعداد التقارير الشهرية تستغرق ثلاثة أيام كاملة من الفريق. أخذت المبادرة وصممت نموذجًا موحدًا وأتمتّ جمع البيانات، ثم درّبت زميلين على استخدامه. النتيجة: انخفض وقت الإعداد من ثلاثة أيام إلى يوم واحد، أي توفير ٦٦٪ من الوقت، واعتمدت الإدارة النموذج رسميًا لثلاثة أقسام أخرى. تعلمت أن التحسين الصغير الموثّق بالأرقام يفتح أبوابًا أكبر من أي وصف عام.",
            "cultural_note": "التواضع المفرط شائع لدى المرشحين العرب: نسبُ إنجازك الشخصي لنفسك بصيغة «أنا» ليس غرورًا في سياق المقابلة — إنه المعلومة التي جاء المقابل ليسمعها.",
        }
    return {
        "score": 68,
        "score_rationale": "Clear structure and an honest situation setup, but the answer has no numbers and the result is stated in passing.",
        "coaching_note": "Before the real interview: attach one measurable number to your result — a percentage, an amount, a duration. An unmeasured answer is a forgettable answer.",
        "what_worked": [
            f'Direct opening that gets into the story immediately: "{quote}…"',
            "Logical flow from problem to action — easy to follow.",
        ],
        "what_missed": [
            "No quantification anywhere — how much time, money, or error rate did your action change?",
            'You said "we" twice where the action was clearly yours — claim your own work.',
            "The result got one sentence at the end; it should be the headline of the answer.",
        ],
        "improved_answer": "In my last role, I noticed our monthly reporting cycle was taking the team three full days. I took the initiative to build a standardized template and automated the data pull, then trained two colleagues on it. The result: preparation time dropped from three days to one — a 66% reduction — and management rolled the template out to three other departments. What I took from it is that a small improvement, documented with numbers, opens bigger doors than any general claim.",
        "cultural_note": 'Over-modesty is the most common pattern among MENA candidates. Saying "I" about work you personally did is not arrogance in an interview — it is the exact information the interviewer came to hear.',
    }


# ---------- 4. Salary coach ----------

def _salary_coach(prompt: str) -> dict:
    return {
        "approach_rating": "adequate",
        "what_worked": [
            "You didn't refuse to discuss numbers — staying in the conversation is already ahead of most candidates here.",
            "You referenced your experience as justification rather than personal need.",
        ],
        "mistakes_made": [
            "You gave a single number instead of a researched range — you anchored low and left nothing to trade.",
            "You softened the ask with an apology. Never apologize for negotiating; it signals you don't believe the number.",
            "You negotiated base salary only and ignored the allowances, which is where this market actually moves.",
        ],
        "optimal_response": "Based on market data for this role and my experience level, I'm targeting a total package in the range of X to Y monthly. I'm flexible on how that's structured between base and allowances — what matters to me is the overall package and the growth path. How is compensation typically structured here?",
        "negotiation_tactics": [
            "Anchor on the total package, then negotiate the components — housing and transport allowances often have more room than base.",
            "Quote the market median as a third-party fact, not a personal demand: 'the data shows' is culturally safer than 'I want'.",
            "After you state your range, stop talking. Silence after a number is the strongest move in this market.",
            "If base is capped by a grid, redirect: education allowance, annual flights, review date after 6 months in writing.",
        ],
        "never_say": [
            "Whatever you think is fair.",
            "Sorry to ask, but is the salary negotiable?",
            "I currently make X, so anything above that works.",
            "I really need this job.",
        ],
        "total_package_breakdown": {
            "base": "Aim for the market median as your base anchor — never your current salary plus a little.",
            "housing": "Standard in the Gulf at 20–25% of base. If quoted as included, ask for the split in writing.",
            "transport": "Usually fixed; small but always ask — it's the easiest yes in the package.",
            "health": "Confirm family coverage, not just employee — this is worth more than a base bump if you relocate.",
            "other": "Annual flights home, education allowance, and a written 6-month review date are all in play.",
            "negotiation_note": "In this market the base figure is often grid-locked, but the package around it is not. Negotiate the package, accept the grid.",
        },
    }


# ---------- 5. Session debrief ----------

def _debrief(prompt: str) -> dict:
    if "Language used: Arabic" in prompt:
        return {
            "headline": "جاهزيتك أعلى من المتوسط، لكن إجاباتك بلا أرقام ستجعلك تبدو أقل من مستواك الحقيقي.",
            "overall_assessment": "بنية إجاباتك سليمة والقصص حقيقية ومقنعة، لكن النمط واضح: تروي ولا تقيس، وتقول «نحن» حيث يجب أن تقول «أنا». هذان العيبان قابلان للإصلاح خلال أيام، وبدونهما سترتفع نتيجتك عشر نقاط على الأقل.",
            "strongest_moment": "السؤال الأول (المبادرة): سياق واضح، تصرّف محدد، وثقة في السرد — هذا هو المستوى المطلوب في بقية الإجابات.",
            "weakest_moment": "سؤال الإنجاز المُرقّم: طُلب منك رقم واحد صريح فقدّمت وصفًا عامًا. هذا السؤال يتكرر في المقابلات الحقيقية بصيغ مختلفة، وغياب الرقم يُقرأ كغياب الأثر.",
            "patterns": [
                "استخدام «نحن» في إنجازات فردية — تواضع يُترجم في التقييم إلى غموض.",
                "النتائج تُذكر في جملة أخيرة عابرة بدل أن تكون عنوان الإجابة.",
                "إطالة في وصف الموقف على حساب التصرف والنتيجة.",
            ],
            "top_3_priorities": [
                "أضف رقمًا واحدًا على الأقل إلى كل قصة من قصصك الخمس الأساسية قبل المقابلة.",
                "أعد صياغة إنجازاتك الفردية بصيغة المتكلم المفرد وتدرّب عليها بصوت عالٍ.",
                "قلّص وصف الموقف إلى جملتين كحد أقصى — الوقت المتبقي للتصرف والنتيجة.",
            ],
            "ready_for_interview": "almost",
            "estimated_days_to_ready": 6,
        }
    return {
        "headline": "You're closer than most candidates, but unmeasured answers are making you look weaker than you are.",
        "overall_assessment": "Your story structure is sound and the examples are clearly real. The pattern holding you back is consistent: you narrate instead of measuring, and you say 'we' where the work was yours. Both are fixable in days, and fixing them is worth ten points or more.",
        "strongest_moment": "Q1 (ownership): tight situation setup, a specific action, and confident delivery — that's the bar the rest of your answers should meet.",
        "weakest_moment": "The quantified-achievement question: you were asked for one explicit number and gave a general description instead. Real interviewers ask this in disguise constantly, and a missing number reads as missing impact.",
        "patterns": [
            "'We' instead of 'I' on individual achievements — modesty that scores as vagueness.",
            "Results mentioned in a final passing sentence instead of leading the answer.",
            "Situation setups running long, eating the time that belongs to action and result.",
        ],
        "top_3_priorities": [
            "Attach at least one number to each of your five core stories before the real interview.",
            "Rewrite your individual achievements in first person singular and rehearse them out loud.",
            "Cap every situation setup at two sentences — spend the rest on action and result.",
        ],
        "ready_for_interview": "almost",
        "estimated_days_to_ready": 6,
    }
