import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useQuery } from "@tanstack/react-query";
import { Clock, Mic, MicOff, Send, TimerOff } from "lucide-react";
import { api, streamSSE } from "@/lib/api";
import { useInterview } from "@/store/interview";
import { useSpeech } from "@/hooks/useSpeech";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";
import { StreamingFeedback } from "@/components/StreamingFeedback";
import { cn } from "@/lib/utils";
import type { AnswerFeedback, Session } from "@/types";

const HAS_ARABIC = /[؀-ۿ]/;

function Timer({ seconds, running }: { seconds: number; running: boolean }) {
  const [left, setLeft] = useState(seconds);
  useEffect(() => setLeft(seconds), [seconds]);
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setLeft((v) => Math.max(0, v - 1)), 1000);
    return () => clearInterval(id);
  }, [running]);
  const mm = Math.floor(left / 60);
  const ss = String(left % 60).padStart(2, "0");
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-mono text-sm",
        left <= 15 ? "border-red-300 bg-red-50 text-red-700" : "border-slate-200 bg-white text-slate-600",
      )}
      dir="ltr"
    >
      <Clock className="h-3.5 w-3.5" />
      {mm}:{ss}
    </span>
  );
}

export default function Interview() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const store = useInterview();

  const session = useQuery({
    queryKey: ["session", sessionId],
    queryFn: () => api<Session>(`/sessions/${sessionId}`),
    enabled: !!sessionId,
  });

  // Hydrate the store on refresh / direct navigation
  useEffect(() => {
    const data = session.data;
    if (!data || !sessionId) return;
    if (store.sessionId !== sessionId) {
      store.startSession(sessionId, data.question_set ?? []);
      for (const turn of data.turns ?? []) {
        if (turn.ai_feedback && turn.score !== null) {
          store.recordResult(turn.turn_number - 1, {
            score: turn.score,
            feedback: turn.ai_feedback,
            answer: turn.user_answer,
          });
        }
      }
      const answered = (data.turns ?? []).map((tn) => tn.turn_number - 1);
      const firstUnanswered = (data.question_set ?? []).findIndex((_, i) => !answered.includes(i));
      store.goTo(firstUnanswered === -1 ? Math.max(0, (data.question_set?.length ?? 1) - 1) : firstUnanswered);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session.data, sessionId]);

  const questions = store.questions;
  const index = store.currentIndex;
  const question = questions[index];
  const existingResult = store.results[index];

  const [answer, setAnswer] = useState("");
  const [raw, setRaw] = useState("");
  const [finalFeedback, setFinalFeedback] = useState<AnswerFeedback | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState("");
  const [showTimer, setShowTimer] = useState(true);
  const answerRef = useRef<HTMLTextAreaElement>(null);

  // Reset the answer panel when moving between questions
  useEffect(() => {
    setAnswer(existingResult?.answer ?? "");
    setRaw("");
    setFinalFeedback(existingResult?.feedback ?? null);
    setStreaming(false);
    setError("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [index, store.sessionId]);

  const speech = useSpeech(session.data?.language ?? i18n.language, (text) =>
    setAnswer((prev) => (prev ? prev + " " : "") + text),
  );

  const answered = finalFeedback !== null;
  const isLast = index >= questions.length - 1;
  const allAnswered = useMemo(
    () => questions.length > 0 && questions.every((_, i) => store.results[i] || (i === index && answered)),
    [questions, store.results, index, answered],
  );

  async function submit() {
    if (!sessionId || !answer.trim() || streaming || answered) return;
    speech.stop();
    setStreaming(true);
    setError("");
    setRaw("");
    await streamSSE(
      `/sessions/${sessionId}/turns`,
      { question_index: index, user_answer: answer },
      {
        onDelta: (text) => setRaw((prev) => prev + text),
        onComplete: (payload) => {
          const feedback = payload.feedback as AnswerFeedback;
          const score = payload.score as number;
          setFinalFeedback(feedback);
          store.recordResult(index, { score, feedback, answer });
        },
        onError: (message) => setError(message),
      },
    );
    setStreaming(false);
  }

  function next() {
    if (isLast) {
      navigate(`/debrief/${sessionId}`);
    } else {
      store.goTo(index + 1);
    }
  }

  if (session.isLoading && questions.length === 0) {
    return <p className="text-slate-500">{t("common.loading")}</p>;
  }
  if (!question) {
    return <p className="text-slate-500">{t("common.error")}</p>;
  }

  const questionIsArabic = HAS_ARABIC.test(question.text);

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      {/* progress header */}
      <div className="flex items-center justify-between gap-4">
        <p className="text-sm font-medium text-slate-600">
          {t("interview.question")} {index + 1} {t("common.of")} {questions.length}
        </p>
        <div className="flex items-center gap-2">
          {showTimer && !answered && (
            <Timer seconds={question.time_guidance_seconds || 120} running={!streaming && !answered} />
          )}
          <button
            onClick={() => setShowTimer(!showTimer)}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100"
            title={showTimer ? t("interview.timerOff") : t("interview.timerOn")}
          >
            <TimerOff className="h-4 w-4" />
          </button>
        </div>
      </div>
      <Progress value={((index + (answered ? 1 : 0)) / questions.length) * 100} />

      {/* question */}
      <Card className="border-brand-200">
        <CardContent className="pt-5">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <Badge>{t(`bank.categories.${question.category}`, question.category)}</Badge>
            <Badge variant="neutral">{question.difficulty}</Badge>
            {question.suggested_framework !== "none" && (
              <Badge variant="warning">
                {t("interview.framework")}: {question.suggested_framework.toUpperCase()}
              </Badge>
            )}
          </div>
          <h2
            className={cn(
              "text-lg font-semibold leading-relaxed text-slate-900",
              questionIsArabic && "ar-text",
            )}
          >
            {question.text}
          </h2>
          {question.what_interviewer_is_really_testing && (
            <p className="mt-2 text-sm text-slate-500">
              <span className="font-medium">{t("interview.testing")}:</span>{" "}
              {question.what_interviewer_is_really_testing}
            </p>
          )}
        </CardContent>
      </Card>

      {/* answer box */}
      {!answered && (
        <Card>
          <CardContent className="space-y-3 pt-5">
            <Textarea
              ref={answerRef}
              rows={7}
              dir="auto"
              placeholder={t("interview.answerPlaceholder")}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              disabled={streaming}
            />
            <div className="flex flex-wrap items-center gap-2">
              <Button onClick={submit} disabled={!answer.trim() || streaming}>
                <Send className="h-4 w-4" />
                {t("interview.submit")}
              </Button>
              {speech.supported ? (
                <Button
                  variant={speech.listening ? "danger" : "outline"}
                  onClick={() => (speech.listening ? speech.stop() : speech.start())}
                  disabled={streaming}
                >
                  {speech.listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  {speech.listening ? t("interview.voiceStop") : t("interview.voiceStart")}
                </Button>
              ) : (
                <span className="text-xs text-slate-400">{t("interview.voiceUnsupported")}</span>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* streaming / final feedback */}
      {(streaming || raw || finalFeedback || error) && (
        <Card>
          <CardContent className="pt-5">
            {error ? (
              <div className="space-y-2">
                <p className="text-sm text-red-600">{error}</p>
                <Button variant="outline" size="sm" onClick={() => setError("")}>
                  {t("common.retry")}
                </Button>
              </div>
            ) : (
              <StreamingFeedback raw={raw} final={finalFeedback} streaming={streaming} />
            )}
          </CardContent>
        </Card>
      )}

      {answered && (
        <div className="flex justify-end gap-2 pb-8">
          <Button onClick={next} size="lg">
            {isLast || allAnswered ? t("interview.finishSession") : t("interview.nextQuestion")}
          </Button>
        </div>
      )}
    </div>
  );
}
