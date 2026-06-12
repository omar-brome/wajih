import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownCircle, ArrowUpCircle, Home, Repeat } from "lucide-react";
import { api, streamSSE } from "@/lib/api";
import { tryPartialJson } from "@/lib/partialJson";
import { useInterview } from "@/store/interview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ScoreBadge } from "@/components/ScoreBadge";
import { StreamingFeedback } from "@/components/StreamingFeedback";
import type { Debrief as DebriefData, Session } from "@/types";

export default function Debrief() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const { t } = useTranslation();
  const navigate = useNavigate();
  const resetInterview = useInterview((s) => s.reset);

  const [raw, setRaw] = useState("");
  const [debrief, setDebrief] = useState<DebriefData | null>(null);
  const [overall, setOverall] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [streaming, setStreaming] = useState(false);
  const started = useRef(false);

  const session = useQuery({
    queryKey: ["session", sessionId],
    queryFn: () => api<Session>(`/sessions/${sessionId}`),
    enabled: !!sessionId,
  });

  useEffect(() => {
    if (!sessionId || started.current) return;
    started.current = true;
    setStreaming(true);
    streamSSE(
      `/sessions/${sessionId}/complete`,
      {},
      {
        onDelta: (text) => setRaw((prev) => prev + text),
        onComplete: (payload) => {
          setDebrief(payload.debrief as DebriefData);
          setOverall(payload.overall_score as number);
          resetInterview();
        },
        onError: (message) => setError(message),
      },
    ).finally(() => setStreaming(false));
  }, [sessionId, resetInterview]);

  const partial = debrief ?? tryPartialJson<DebriefData>(raw);
  const verdictVariant =
    partial?.ready_for_interview === "yes"
      ? "success"
      : partial?.ready_for_interview === "almost"
        ? "warning"
        : "danger";

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="text-2xl font-bold">{t("debrief.title")}</h1>

      {error && (
        <Card className="border-red-200">
          <CardContent className="pt-5">
            <p className="text-sm text-red-600">{error}</p>
          </CardContent>
        </Card>
      )}

      {!partial && streaming && (
        <Card>
          <CardContent className="flex items-center gap-3 py-8">
            <span className="flex gap-1">
              <span className="typing-dot h-2.5 w-2.5 rounded-full bg-brand-600" />
              <span className="typing-dot h-2.5 w-2.5 rounded-full bg-brand-600" />
              <span className="typing-dot h-2.5 w-2.5 rounded-full bg-brand-600" />
            </span>
            <p className="text-sm text-slate-500">{t("debrief.generating")}</p>
          </CardContent>
        </Card>
      )}

      {partial && (
        <>
          <Card className="border-brand-300">
            <CardContent className="pt-5">
              <div className="flex items-start justify-between gap-4">
                <div>
                  {partial.headline && (
                    <p className="text-lg font-semibold text-slate-900">“{partial.headline}”</p>
                  )}
                  {partial.overall_assessment && (
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {partial.overall_assessment}
                    </p>
                  )}
                </div>
                {overall !== null && <ScoreBadge score={overall} className="h-14 min-w-14 text-lg" />}
              </div>
              {partial.ready_for_interview && (
                <div className="mt-4 flex flex-wrap items-center gap-3">
                  <span className="text-sm font-medium text-slate-700">{t("debrief.verdict")}</span>
                  <Badge variant={verdictVariant}>
                    {t(`debrief.ready.${partial.ready_for_interview}`)}
                  </Badge>
                  {partial.estimated_days_to_ready !== undefined &&
                    partial.ready_for_interview !== "yes" && (
                      <span className="text-sm text-slate-500">
                        {t("debrief.daysToReady", { days: partial.estimated_days_to_ready })}
                      </span>
                    )}
                </div>
              )}
            </CardContent>
          </Card>

          <div className="grid gap-5 md:grid-cols-2">
            {partial.strongest_moment && (
              <Card className="border-emerald-200">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-emerald-700">
                    <ArrowUpCircle className="h-4 w-4" />
                    {t("debrief.strongest")}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-slate-700">{partial.strongest_moment}</p>
                </CardContent>
              </Card>
            )}
            {partial.weakest_moment && (
              <Card className="border-red-200">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-red-700">
                    <ArrowDownCircle className="h-4 w-4" />
                    {t("debrief.weakest")}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-slate-700">{partial.weakest_moment}</p>
                </CardContent>
              </Card>
            )}
          </div>

          {partial.patterns && partial.patterns.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>{t("debrief.patterns")}</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-inside list-disc space-y-1 text-sm text-slate-700">
                  {partial.patterns.map((p, i) => (
                    <li key={i}>{p}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {partial.top_3_priorities && partial.top_3_priorities.length > 0 && (
            <Card className="border-brand-200 bg-brand-50/50">
              <CardHeader>
                <CardTitle>{t("debrief.priorities")}</CardTitle>
              </CardHeader>
              <CardContent>
                <ol className="space-y-2">
                  {partial.top_3_priorities.map((priority, i) => (
                    <li key={i} className="flex items-start gap-3 text-sm text-slate-800">
                      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-700 text-xs font-bold text-white">
                        {i + 1}
                      </span>
                      {priority}
                    </li>
                  ))}
                </ol>
              </CardContent>
            </Card>
          )}
        </>
      )}

      {/* per-question breakdown */}
      {session.data?.turns && session.data.turns.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>
              {t("interview.question")} × {session.data.turns.length}
            </CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100">
            {session.data.turns.map((turn) => (
              <details key={turn.id} className="group py-3">
                <summary className="flex cursor-pointer items-center justify-between gap-3 text-sm font-medium text-slate-800">
                  <span className="line-clamp-2">
                    Q{turn.turn_number}. {turn.question_text}
                  </span>
                  {turn.score !== null && <ScoreBadge score={turn.score} className="h-8 min-w-8 text-xs" />}
                </summary>
                <div className="mt-3">
                  <StreamingFeedback raw="" final={turn.ai_feedback} streaming={false} />
                </div>
              </details>
            ))}
          </CardContent>
        </Card>
      )}

      {(debrief || error) && (
        <div className="flex flex-wrap gap-2 pb-10">
          <Button variant="outline" onClick={() => navigate("/questions")}>
            <Repeat className="h-4 w-4" />
            {t("debrief.practiceWeak")}
          </Button>
          <Link to="/">
            <Button>
              <Home className="h-4 w-4" />
              {t("debrief.backHome")}
            </Button>
          </Link>
        </div>
      )}
    </div>
  );
}
