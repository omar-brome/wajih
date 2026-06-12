import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Building2, Flame, Sparkles, Target, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { useInterview } from "@/store/interview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ScoreBadge } from "@/components/ScoreBadge";
import type { BankQuestion, Jd, Progress as ProgressData, Session } from "@/types";

const CATEGORY_TO_SESSION: Record<string, string> = {
  salary: "salary_negotiation",
  technical: "technical",
  behavioral: "behavioral",
  situational: "behavioral",
  cultural: "mixed",
};

function ReadinessRing({ value }: { value: number }) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  return (
    <div className="relative h-32 w-32">
      <svg viewBox="0 0 120 120" className="h-32 w-32 -rotate-90">
        <circle cx="60" cy="60" r={radius} fill="none" stroke="#e2e8f0" strokeWidth="10" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke="#0f766e"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - value / 100)}
          className="transition-all duration-700"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold text-slate-900">{value}</span>
        <span className="text-xs text-slate-500">/100</span>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const user = useAuth((s) => s.user);
  const startInterview = useInterview((s) => s.startSession);

  const progress = useQuery({ queryKey: ["progress"], queryFn: () => api<ProgressData>("/progress") });
  const sessions = useQuery({ queryKey: ["sessions"], queryFn: () => api<Session[]>("/sessions") });
  const jds = useQuery({ queryKey: ["jds"], queryFn: () => api<Jd[]>("/jd") });

  const [jdText, setJdText] = useState("");
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");

  const analyze = useMutation({
    mutationFn: () =>
      api<Jd>("/jd/analyze", {
        method: "POST",
        body: { jd_text: jdText, company_name: company || null, role_title: role || null },
      }),
    onSuccess: (jd) => navigate(`/prep/${jd.id}`),
  });

  const practiceQuestion = useMutation({
    mutationFn: (question: BankQuestion) =>
      api<Session>("/sessions", {
        method: "POST",
        body: {
          session_type: CATEGORY_TO_SESSION[question.category ?? "behavioral"] ?? "behavioral",
          language: user?.target_language ?? "en",
          question_id: question.id,
        },
      }),
    onSuccess: (session) => {
      startInterview(session.id, session.question_set ?? []);
      navigate(`/interview/${session.id}`);
    },
  });

  const p = progress.data;
  const recommended = p?.recommended_question;
  const recommendedText =
    recommended &&
    (i18n.language === "ar" && recommended.text_ar ? recommended.text_ar : recommended.text_en);
  const publicJds = (jds.data ?? []).filter((jd) => jd.is_public).slice(0, 8);

  return (
    <div className="space-y-6">
      {/* stats row */}
      <div className="grid gap-4 md:grid-cols-3">
        <Card className="md:row-span-1">
          <CardContent className="flex items-center gap-5 pt-5">
            {p ? <ReadinessRing value={p.readiness_score} /> : <Skeleton className="h-32 w-32 rounded-full" />}
            <div>
              <p className="font-semibold text-slate-900">{t("dashboard.readiness")}</p>
              {p && (
                <p className="mt-1 text-sm text-slate-500">
                  {t("dashboard.aiCalls", { used: p.ai_calls_today, limit: p.ai_calls_limit })}
                </p>
              )}
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="grid grid-cols-2 gap-4 pt-5">
            <div>
              <div className="flex items-center gap-1.5 text-sm text-slate-500">
                <Flame className="h-4 w-4 text-orange-500" />
                {t("dashboard.streak")}
              </div>
              <p className="text-2xl font-bold">{p?.streak_days ?? "–"}</p>
            </div>
            <div>
              <div className="flex items-center gap-1.5 text-sm text-slate-500">
                <Target className="h-4 w-4 text-brand-600" />
                {t("dashboard.answered")}
              </div>
              <p className="text-2xl font-bold">{p?.questions_answered ?? "–"}</p>
            </div>
            <div>
              <div className="flex items-center gap-1.5 text-sm text-slate-500">
                <TrendingUp className="h-4 w-4 text-emerald-600" />
                {t("dashboard.avgScore")}
              </div>
              <p className="text-2xl font-bold">{p?.avg_score ?? "–"}</p>
            </div>
            <div className="space-y-1 text-sm">
              {p?.strongest_category && (
                <p>
                  <span className="text-slate-500">{t("dashboard.strongest")}: </span>
                  <Badge variant="success">{t(`bank.categories.${p.strongest_category}`)}</Badge>
                </p>
              )}
              {p?.weakest_category && (
                <p>
                  <span className="text-slate-500">{t("dashboard.weakest")}: </span>
                  <Badge variant="danger">{t(`bank.categories.${p.weakest_category}`)}</Badge>
                </p>
              )}
            </div>
          </CardContent>
        </Card>
        <Card className="border-brand-200 bg-gradient-to-br from-brand-50 to-white">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-brand-700" />
              {t("dashboard.practiceToday")}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {recommended ? (
              <>
                <p className={recommendedText && /[؀-ۿ]/.test(recommendedText) ? "ar-text text-sm" : "text-sm"}>
                  {recommendedText}
                </p>
                <Button
                  size="sm"
                  className="mt-3"
                  disabled={practiceQuestion.isPending}
                  onClick={() => practiceQuestion.mutate(recommended)}
                >
                  {t("dashboard.practiceThis")}
                </Button>
              </>
            ) : (
              <Skeleton className="h-16 w-full" />
            )}
          </CardContent>
        </Card>
      </div>

      {/* new JD prep */}
      <Card>
        <CardHeader>
          <CardTitle>{t("dashboard.newPrep")}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Textarea
            rows={5}
            placeholder={t("dashboard.pasteJd")}
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input placeholder={t("dashboard.companyName")} value={company} onChange={(e) => setCompany(e.target.value)} />
            <Input placeholder={t("dashboard.roleTitle")} value={role} onChange={(e) => setRole(e.target.value)} />
          </div>
          {analyze.isError && (
            <p className="text-sm text-red-600">{(analyze.error as Error).message}</p>
          )}
          <Button disabled={jdText.trim().length < 80 || analyze.isPending} onClick={() => analyze.mutate()}>
            {analyze.isPending ? t("dashboard.analyzing") : t("dashboard.analyze")}
          </Button>

          {publicJds.length > 0 && (
            <div className="border-t border-slate-100 pt-3">
              <p className="mb-2 text-sm text-slate-500">{t("dashboard.seeded")}</p>
              <div className="flex flex-wrap gap-2">
                {publicJds.map((jd) => (
                  <button
                    key={jd.id}
                    onClick={() => navigate(`/prep/${jd.id}`)}
                    className="flex items-center gap-1.5 rounded-full border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700 hover:border-brand-400 hover:bg-brand-50"
                  >
                    <Building2 className="h-3.5 w-3.5 text-brand-700" />
                    {jd.company_name} — {jd.role_title}
                  </button>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* recent sessions */}
      <Card>
        <CardHeader>
          <CardTitle>{t("dashboard.recentSessions")}</CardTitle>
        </CardHeader>
        <CardContent>
          {sessions.data && sessions.data.length === 0 && (
            <p className="text-sm text-slate-500">{t("dashboard.noSessions")}</p>
          )}
          <ul className="divide-y divide-slate-100">
            {(sessions.data ?? []).slice(0, 8).map((s) => (
              <li key={s.id} className="flex items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-medium text-slate-800">
                    {t(`prep.types.${s.session_type ?? "mixed"}`)}
                    <span className="ms-2 text-xs text-slate-400">
                      {new Date(s.started_at).toLocaleDateString(i18n.language === "ar" ? "ar" : "en")}
                    </span>
                  </p>
                  <Badge variant={s.status === "completed" ? "success" : "warning"} className="mt-1">
                    {s.status === "completed" ? t("dashboard.completed") : t("dashboard.inProgress")}
                  </Badge>
                </div>
                <div className="flex items-center gap-3">
                  {s.overall_score !== null && <ScoreBadge score={s.overall_score} />}
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() =>
                      navigate(s.status === "completed" ? `/debrief/${s.id}` : `/interview/${s.id}`)
                    }
                  >
                    {s.status === "completed" ? t("dashboard.viewDebrief") : t("dashboard.continue")}
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
