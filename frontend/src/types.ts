export interface User {
  id: string;
  email: string;
  full_name: string | null;
  country: string | null;
  native_language: string | null;
  target_language: string | null;
  experience_years: number | null;
  current_role: string | null;
  target_role: string | null;
  target_industries: string[] | null;
  target_companies: string[] | null;
  cv_uploaded: boolean;
}

export interface JdAnalysis {
  role_summary: string;
  must_have_skills: string[];
  nice_to_have_skills: string[];
  likely_interview_rounds: { round: string; format: string; likely_focus: string }[];
  red_flags: string[];
  mena_context: string;
  cv_gaps: string[];
  preparation_priorities: string[];
}

export interface Jd {
  id: string;
  company_name: string | null;
  role_title: string | null;
  jd_text: string;
  country: string | null;
  industry: string | null;
  is_public: boolean;
  ai_analysis: JdAnalysis | null;
  created_at: string;
}

export interface GeneratedQuestion {
  text: string;
  category: string;
  difficulty: string;
  what_interviewer_is_really_testing: string;
  suggested_framework: string;
  time_guidance_seconds: number;
}

export interface AnswerFeedback {
  score?: number;
  score_rationale?: string;
  coaching_note?: string;
  what_worked?: string[];
  what_missed?: string[];
  improved_answer?: string;
  cultural_note?: string | null;
  // salary-coach variant
  approach_rating?: "strong" | "adequate" | "weak";
  mistakes_made?: string[];
  optimal_response?: string;
  negotiation_tactics?: string[];
  never_say?: string[];
  total_package_breakdown?: {
    base: string;
    housing: string | null;
    transport: string | null;
    health: string | null;
    other: string | null;
    negotiation_note: string;
  };
}

export interface Turn {
  id: string;
  question_text: string;
  category: string | null;
  user_answer: string;
  ai_feedback: AnswerFeedback | null;
  score: number | null;
  turn_number: number;
  answered_at: string;
}

export interface Session {
  id: string;
  jd_id: string | null;
  session_type: string | null;
  language: string | null;
  status: string | null;
  overall_score: number | null;
  question_set: GeneratedQuestion[] | null;
  debrief: Debrief | null;
  started_at: string;
  ended_at: string | null;
  turns?: Turn[];
}

export interface Debrief {
  headline: string;
  overall_assessment: string;
  strongest_moment: string;
  weakest_moment: string;
  patterns: string[];
  top_3_priorities: string[];
  ready_for_interview: "yes" | "almost" | "not yet";
  estimated_days_to_ready: number;
}

export interface BankQuestion {
  id: string;
  text_en: string;
  text_ar: string | null;
  text_fr: string | null;
  category: string | null;
  difficulty: string | null;
  industries: string[] | null;
  companies: string[] | null;
  is_mena_specific: boolean;
  framework: string | null;
}

export interface SalaryRow {
  id: string;
  role_title: string;
  industry: string | null;
  country: string;
  experience_band: string | null;
  currency: string | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_median: number | null;
  includes_benefits: string | null;
  source: string | null;
}

export interface Progress {
  sessions_done: number;
  questions_answered: number;
  avg_score: number | null;
  strongest_category: string | null;
  weakest_category: string | null;
  streak_days: number;
  last_active: string | null;
  readiness_score: number;
  ai_calls_today: number;
  ai_calls_limit: number;
  recommended_question: BankQuestion | null;
}
