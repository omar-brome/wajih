import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, Award, FileSearch, Flag, ListChecks, MapPin, Play } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { useInterview } from "@/store/interview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import type { Jd, Session } from "@/types";

export default function JdPrep() {
  const { jdId } = useParams<{ jdId: string }>();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const user = useAuth((s) => s.user);
  const startInterview = useInterview((s) => s.startSession);

  const jd = useQuery({
    queryKey: ["jd", jdId],
    queryFn: () => api<Jd>(`/jd/${jdId}`),
    enabled: !!jdId,
  });

  const analyzeExisting = useMutation({
    mutationFn: () => api<Jd>(`/jd/${jdId}/analyze`, { method: "POST" }),
    onSuccess: (data) => {
      // public JDs are cloned into a private copy — follow the new id
      queryClient.setQueryData(["jd", data.id], data);
      if (data.id !== jdId) navigate(`/prep/${data.id}`, { replace: true });
    },
  });

  const [sessionType, setSessionType] = useState("mixed");
  const [language, setLanguage] = useState(user?.target_language ?? "en");
  const [count, setCount] = useState(8);

  const startMock = useMutation({
    mutationFn: async () => {
      const session = await api<Session>("/sessions", {
        method: "POST",
        body: { jd_id: jdId, session_type: sessionType, language },
      });
      return api<Session>(`/sessions/${session.id}/questions`, {
        method: "POST",
        body: { count },
      });
    },
    onSuccess: (session) => {
      startInterview(session.id, session.question_set ?? []);
      navigate(`/interview/${session.id}`);
    },
  });

  const data = jd.data;
  const analysis = data?.ai_analysis;

  if (jd.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-1/2" />
        <Skeleton className="h-48 w-full" />
        <Skeleton className="h-48 w-full" />
      </div>
    );
  }
  if (!data) return <p className="text-slate-500">{t("common.error")}</p>;

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">
          {data.role_title ?? t("prep.title")}
          {data.company_name && <span className="text-brand-700"> · {data.company_name}</span>}
        </h1>
        {data.country && (
          <p className="mt-1 flex items-center gap-1 text-sm text-slate-500">
            <MapPin className="h-3.5 w-3.5" />
            {t(`onboarding.countries.${data.country}`, data.country)}
          </p>
        )}
      </div>

      {!analysis ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-3 py-10 text-center">
            <FileSearch className="h-10 w-10 text-brand-600" />
            <p className="text-sm text-slate-500">{t("prep.noAnalysis")}</p>
            {analyzeExisting.isError && (
              <p className="text-sm text-red-600">{(analyzeExisting.error as Error).message}</p>
            )}
            <Button onClick={() => analyzeExisting.mutate()} disabled={analyzeExisting.isPending}>
              {analyzeExisting.isPending ? t("dashboard.analyzing") : t("prep.analyzeNow")}
            </Button>
          </CardContent>
        </Card>
      ) : (
        <>
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileSearch className="h-4 w-4 text-brand-700" />
                {t("prep.roleSummary")}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-relaxed text-slate-700">{analysis.role_summary}</p>
              <div className="rounded-lg border border-brand-200 bg-brand-50 p-3 text-sm text-brand-900">
                <span className="font-semibold">{t("prep.menaContext")}: </span>
                {analysis.mena_context}
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <p className="mb-2 text-sm font-semibold text-slate-800">{t("prep.mustHave")}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {analysis.must_have_skills.map((s) => (
                      <Badge key={s}>{s}</Badge>
                    ))}
                  </div>
                </div>
                <div>
                  <p className="mb-2 text-sm font-semibold text-slate-800">{t("prep.niceToHave")}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {analysis.nice_to_have_skills.map((s) => (
                      <Badge key={s} variant="neutral">
                        {s}
                      </Badge>
                    ))}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-5 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ListChecks className="h-4 w-4 text-brand-700" />
                  {t("prep.rounds")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <ol className="space-y-3">
                  {analysis.likely_interview_rounds.map((round, i) => (
                    <li key={i} className="flex gap-3">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-800">
                        {i + 1}
                      </span>
                      <div className="text-sm">
                        <p className="font-medium text-slate-800">
                          {round.round} <span className="font-normal text-slate-400">· {round.format}</span>
                        </p>
                        <p className="text-slate-500">{round.likely_focus}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>

            <div className="space-y-5">
              {analysis.red_flags.length > 0 && (
                <Card className="border-red-200">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-red-700">
                      <Flag className="h-4 w-4" />
                      {t("prep.redFlags")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
                      {analysis.red_flags.map((flag, i) => (
                        <li key={i}>{flag}</li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              )}
              {analysis.cv_gaps.length > 0 && (
                <Card className="border-amber-200">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-amber-700">
                      <AlertTriangle className="h-4 w-4" />
                      {t("prep.cvGaps")}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
                      {analysis.cv_gaps.map((gap, i) => (
                        <li key={i}>{gap}</li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              )}
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Award className="h-4 w-4 text-brand-700" />
                {t("prep.priorities")}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ol className="space-y-2">
                {analysis.preparation_priorities.map((priority, i) => (
                  <li key={i} className="flex items-start gap-3 text-sm text-slate-700">
                    <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">
                      {i + 1}
                    </span>
                    {priority}
                  </li>
                ))}
              </ol>
            </CardContent>
          </Card>
        </>
      )}

      {/* start mock interview */}
      <Card className="border-brand-300 bg-gradient-to-br from-brand-50 to-white">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Play className="h-4 w-4 text-brand-700" />
            {t("prep.startMock")}
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <Label>{t("prep.sessionType")}</Label>
              <Select value={sessionType} onChange={(e) => setSessionType(e.target.value)}>
                {["mixed", "behavioral", "technical", "salary_negotiation"].map((type) => (
                  <option key={type} value={type}>
                    {t(`prep.types.${type}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>{t("prep.language")}</Label>
              <Select value={language} onChange={(e) => setLanguage(e.target.value)}>
                {["en", "ar", "fr"].map((l) => (
                  <option key={l} value={l}>
                    {t(`onboarding.languages.${l}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>{t("prep.questionCount")}</Label>
              <Select value={count} onChange={(e) => setCount(Number(e.target.value))}>
                {[6, 8, 10, 12].map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </Select>
            </div>
          </div>
          {startMock.isError && (
            <p className="mt-2 text-sm text-red-600">{(startMock.error as Error).message}</p>
          )}
          <Button
            size="lg"
            className="mt-4 w-full sm:w-auto"
            disabled={startMock.isPending}
            onClick={() => startMock.mutate()}
          >
            {startMock.isPending ? t("prep.generating") : t("prep.startMock")}
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
