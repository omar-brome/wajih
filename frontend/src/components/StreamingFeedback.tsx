import { useMemo, useRef } from "react";
import { useTranslation } from "react-i18next";
import { AlertTriangle, CheckCircle2, Lightbulb, Quote, XCircle } from "lucide-react";
import { tryPartialJson } from "@/lib/partialJson";
import type { AnswerFeedback } from "@/types";
import { ScoreBadge } from "./ScoreBadge";
import { Badge } from "./ui/badge";

function TypingIndicator({ label }: { label: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-slate-500">
      <span className="flex gap-1">
        <span className="typing-dot h-2 w-2 rounded-full bg-brand-600" />
        <span className="typing-dot h-2 w-2 rounded-full bg-brand-600" />
        <span className="typing-dot h-2 w-2 rounded-full bg-brand-600" />
      </span>
      {label}
    </div>
  );
}

function Section({
  icon,
  title,
  children,
}: {
  icon: React.ReactNode;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div>
      <div className="mb-1.5 flex items-center gap-2 text-sm font-semibold text-slate-800">
        {icon}
        {title}
      </div>
      {children}
    </div>
  );
}

function List({ items, tone }: { items: string[]; tone: "good" | "bad" }) {
  return (
    <ul className="space-y-1.5">
      {items.map((item, i) => (
        <li key={i} className="flex items-start gap-2 text-sm text-slate-700">
          {tone === "good" ? (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          ) : (
            <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-500" />
          )}
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

/** Renders coach feedback progressively from the raw SSE buffer, then the final object. */
export function StreamingFeedback({
  raw,
  final,
  streaming,
}: {
  raw: string;
  final: AnswerFeedback | null;
  streaming: boolean;
}) {
  const { t } = useTranslation();
  // A truncated buffer occasionally fails to repair for one chunk; holding the last
  // good parse prevents the rendered feedback from flickering mid-stream.
  const lastGood = useRef<AnswerFeedback | null>(null);
  const feedback = useMemo<AnswerFeedback | null>(() => {
    if (final) return final;
    if (!raw) {
      lastGood.current = null;
      return null;
    }
    const parsed = tryPartialJson<AnswerFeedback>(raw);
    if (parsed) lastGood.current = parsed;
    return lastGood.current;
  }, [raw, final]);

  if (!feedback) {
    return streaming ? <TypingIndicator label={t("interview.evaluating")} /> : null;
  }

  const isSalary = feedback.approach_rating !== undefined || feedback.optimal_response !== undefined;
  const approachVariant =
    feedback.approach_rating === "strong"
      ? "success"
      : feedback.approach_rating === "weak"
        ? "danger"
        : "warning";

  return (
    <div className="space-y-5">
      <div className="flex items-center gap-3">
        {feedback.score !== undefined && <ScoreBadge score={feedback.score} />}
        {isSalary && feedback.approach_rating && (
          <Badge variant={approachVariant}>{t(`interview.approach.${feedback.approach_rating}`)}</Badge>
        )}
        {feedback.score_rationale && (
          <p className="text-sm text-slate-600">{feedback.score_rationale}</p>
        )}
      </div>

      {feedback.coaching_note && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 p-3">
          <div className="mb-1 flex items-center gap-2 text-sm font-semibold text-amber-900">
            <Lightbulb className="h-4 w-4" />
            {t("interview.coachingNote")}
          </div>
          <p className="text-sm text-amber-900">{feedback.coaching_note}</p>
        </div>
      )}

      {feedback.what_worked && feedback.what_worked.length > 0 && (
        <Section icon={<CheckCircle2 className="h-4 w-4 text-emerald-600" />} title={t("interview.whatWorked")}>
          <List items={feedback.what_worked} tone="good" />
        </Section>
      )}

      {(feedback.what_missed?.length || feedback.mistakes_made?.length) ? (
        <Section
          icon={<XCircle className="h-4 w-4 text-red-500" />}
          title={isSalary ? t("interview.mistakes") : t("interview.whatMissed")}
        >
          <List items={feedback.what_missed ?? feedback.mistakes_made ?? []} tone="bad" />
        </Section>
      ) : null}

      {(feedback.improved_answer || feedback.optimal_response) && (
        <Section
          icon={<Quote className="h-4 w-4 text-brand-700" />}
          title={isSalary ? t("interview.optimalResponse") : t("interview.improvedAnswer")}
        >
          <blockquote className="whitespace-pre-wrap rounded-lg border-s-4 border-brand-600 bg-brand-50/60 p-3 text-sm leading-relaxed text-slate-800">
            {feedback.improved_answer ?? feedback.optimal_response}
          </blockquote>
        </Section>
      )}

      {feedback.negotiation_tactics && feedback.negotiation_tactics.length > 0 && (
        <Section icon={<Lightbulb className="h-4 w-4 text-brand-700" />} title={t("interview.tactics")}>
          <List items={feedback.negotiation_tactics} tone="good" />
        </Section>
      )}

      {feedback.never_say && feedback.never_say.length > 0 && (
        <Section icon={<AlertTriangle className="h-4 w-4 text-red-600" />} title={t("interview.neverSay")}>
          <ul className="space-y-1">
            {feedback.never_say.map((phrase, i) => (
              <li key={i} className="text-sm text-red-700 line-through decoration-red-300">
                “{phrase}”
              </li>
            ))}
          </ul>
        </Section>
      )}

      {feedback.total_package_breakdown && (
        <Section icon={<CheckCircle2 className="h-4 w-4 text-brand-700" />} title={t("interview.package")}>
          <div className="overflow-hidden rounded-lg border border-slate-200 text-sm">
            {(
              [
                ["base", feedback.total_package_breakdown.base],
                ["housing", feedback.total_package_breakdown.housing],
                ["transport", feedback.total_package_breakdown.transport],
                ["health", feedback.total_package_breakdown.health],
                ["other", feedback.total_package_breakdown.other],
              ] as const
            )
              .filter(([, value]) => value)
              .map(([key, value]) => (
                <div key={key} className="flex justify-between gap-4 border-b border-slate-100 px-3 py-2 last:border-0">
                  <span className="font-medium text-slate-600">{t(`interview.${key}`)}</span>
                  <span className="text-slate-800">{value}</span>
                </div>
              ))}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            {feedback.total_package_breakdown.negotiation_note}
          </p>
        </Section>
      )}

      {feedback.cultural_note && (
        <div className="rounded-lg border border-brand-200 bg-brand-50 p-3">
          <div className="mb-1 text-sm font-semibold text-brand-900">{t("interview.culturalNote")}</div>
          <p className="text-sm text-brand-900">{feedback.cultural_note}</p>
        </div>
      )}

      {streaming && !final && <TypingIndicator label={t("interview.evaluating")} />}
    </div>
  );
}
