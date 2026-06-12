import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Globe, Play } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { useInterview } from "@/store/interview";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { BankQuestion, Session } from "@/types";

const CATEGORY_TO_SESSION: Record<string, string> = {
  salary: "salary_negotiation",
  technical: "technical",
  behavioral: "behavioral",
  situational: "behavioral",
  cultural: "mixed",
};

const CATEGORIES = ["behavioral", "technical", "situational", "cultural", "salary"];
const DIFFICULTIES = ["entry", "mid", "senior", "executive"];
const COMPANIES = [
  "Aramco", "STC", "Majid Al Futtaim", "Middle East Airlines", "Banque Audi",
  "Chalhoub Group", "Alshaya", "ADNOC", "du", "Agility", "BLOM Bank", "touch",
  "Emirates NBD", "Careem", "Talabat", "Almarai", "SABIC", "Zain", "Orange Egypt", "Noon",
];
const INDUSTRIES = [
  "banking", "telecom", "oil_gas", "tech", "retail", "ecommerce", "aviation",
  "government", "fmcg", "construction", "logistics", "hospitality", "healthcare",
  "consulting", "education", "media",
];

export default function QuestionBank() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const user = useAuth((s) => s.user);
  const startInterview = useInterview((s) => s.startSession);

  const [category, setCategory] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [industry, setIndustry] = useState("");
  const [company, setCompany] = useState("");
  const [menaOnly, setMenaOnly] = useState(false);
  const [search, setSearch] = useState("");
  const [flipped, setFlipped] = useState<Set<string>>(new Set());

  const params = new URLSearchParams();
  if (category) params.set("category", category);
  if (difficulty) params.set("difficulty", difficulty);
  if (industry) params.set("industry", industry);
  if (company) params.set("company", company);
  if (menaOnly) params.set("mena_only", "true");
  if (search.trim()) params.set("q", search.trim());

  const questions = useQuery({
    queryKey: ["questions", params.toString()],
    queryFn: () => api<BankQuestion[]>(`/questions?${params.toString()}`),
  });

  const practice = useMutation({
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

  function toggleFlip(id: string) {
    setFlipped((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold">{t("bank.title")}</h1>

      {/* filters */}
      <Card>
        <CardContent className="grid gap-3 pt-5 sm:grid-cols-2 lg:grid-cols-5">
          <Select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">{t("bank.filterCategory")}: {t("common.all")}</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{t(`bank.categories.${c}`)}</option>
            ))}
          </Select>
          <Select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">{t("bank.filterDifficulty")}: {t("common.all")}</option>
            {DIFFICULTIES.map((d) => (
              <option key={d} value={d}>{t(`bank.difficulties.${d}`)}</option>
            ))}
          </Select>
          <Select value={industry} onChange={(e) => setIndustry(e.target.value)}>
            <option value="">{t("bank.filterIndustry")}: {t("common.all")}</option>
            {INDUSTRIES.map((slug) => (
              <option key={slug} value={slug}>{slug.replace("_", " & ")}</option>
            ))}
          </Select>
          <Select value={company} onChange={(e) => setCompany(e.target.value)}>
            <option value="">{t("bank.filterCompany")}: {t("common.all")}</option>
            {COMPANIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </Select>
          <Input
            placeholder={t("bank.searchPlaceholder")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <label className="flex items-center gap-2 text-sm text-slate-600 sm:col-span-2">
            <input
              type="checkbox"
              checked={menaOnly}
              onChange={(e) => setMenaOnly(e.target.checked)}
              className="h-4 w-4 rounded border-slate-300 accent-brand-700"
            />
            {t("bank.menaOnly")}
          </label>
        </CardContent>
      </Card>

      {/* list */}
      {questions.data?.length === 0 && <p className="text-sm text-slate-500">{t("bank.empty")}</p>}
      <div className="grid gap-3 md:grid-cols-2">
        {(questions.data ?? []).map((q) => {
          const showArabic = flipped.has(q.id)
            ? i18n.language !== "ar"
            : i18n.language === "ar" && !!q.text_ar;
          const text = showArabic && q.text_ar ? q.text_ar : q.text_en;
          return (
            <Card key={q.id} className="flex flex-col">
              <CardContent className="flex flex-1 flex-col gap-3 pt-5">
                <div className="flex flex-wrap items-center gap-1.5">
                  {q.category && <Badge>{t(`bank.categories.${q.category}`)}</Badge>}
                  {q.difficulty && <Badge variant="neutral">{t(`bank.difficulties.${q.difficulty}`)}</Badge>}
                  {q.framework && <Badge variant="warning">{t(`bank.frameworks.${q.framework}`, q.framework)}</Badge>}
                  {q.is_mena_specific && <Badge variant="success">MENA</Badge>}
                  {(q.companies ?? []).map((c) => (
                    <Badge key={c} variant="neutral">{c}</Badge>
                  ))}
                </div>
                <p className={cn("flex-1 text-sm font-medium leading-relaxed text-slate-800", showArabic && "ar-text")}>
                  {text}
                </p>
                <div className="flex items-center justify-between gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={practice.isPending}
                    onClick={() => practice.mutate(q)}
                  >
                    <Play className="h-3.5 w-3.5" />
                    {t("bank.practice")}
                  </Button>
                  {q.text_ar && (
                    <button
                      onClick={() => toggleFlip(q.id)}
                      className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs text-slate-500 hover:bg-slate-100"
                    >
                      <Globe className="h-3.5 w-3.5" />
                      {showArabic ? "EN" : "عربي"}
                    </button>
                  )}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
