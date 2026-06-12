import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useMutation, useQuery } from "@tanstack/react-query";
import { HandCoins, Info } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { useInterview } from "@/store/interview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import type { SalaryRow, Session } from "@/types";

const COUNTRIES = ["lb", "sa", "ae", "eg", "jo", "kw"];
const BANDS = ["entry", "mid", "senior"];

function formatMoney(value: number | null, currency: string | null): string {
  if (value === null) return "–";
  return `${value.toLocaleString()} ${currency ?? ""}`;
}

function RangeBar({ row }: { row: SalaryRow }) {
  const { t } = useTranslation();
  if (row.salary_min === null || row.salary_max === null) return null;
  const median = row.salary_median ?? (row.salary_min + row.salary_max) / 2;
  const span = row.salary_max - row.salary_min || 1;
  const medianPct = ((median - row.salary_min) / span) * 100;
  return (
    <div className="space-y-1.5">
      <div className="relative h-3 rounded-full bg-gradient-to-r from-brand-100 via-brand-300 to-brand-600">
        <span
          className="absolute top-1/2 h-5 w-1.5 -translate-y-1/2 rounded-full bg-slate-900"
          style={{ insetInlineStart: `${medianPct}%` }}
          title={`${t("salary.median")}: ${formatMoney(median, row.currency)}`}
        />
      </div>
      <div className="flex justify-between text-xs text-slate-500" dir="ltr">
        <span>{formatMoney(row.salary_min, row.currency)}</span>
        <span className="font-semibold text-slate-800">
          {t("salary.median")}: {formatMoney(row.salary_median, row.currency)}
        </span>
        <span>{formatMoney(row.salary_max, row.currency)}</span>
      </div>
    </div>
  );
}

export default function Salary() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const user = useAuth((s) => s.user);
  const startInterview = useInterview((s) => s.startSession);

  const [role, setRole] = useState("Software Engineer");
  const [country, setCountry] = useState(user?.country && COUNTRIES.includes(user.country) ? user.country : "ae");
  const [band, setBand] = useState("mid");

  const roles = useQuery({ queryKey: ["salary-roles"], queryFn: () => api<string[]>("/salary/roles") });
  const rows = useQuery({
    queryKey: ["salary", role, country, band],
    queryFn: () =>
      api<SalaryRow[]>(
        `/salary?role=${encodeURIComponent(role)}&country=${country}&experience_band=${band}`,
      ),
  });

  // anonymous report form
  const [report, setReport] = useState({
    role_title: "",
    country: "ae",
    experience_band: "mid",
    currency: "AED",
    salary_min: "",
    salary_max: "",
    includes_benefits: "",
  });
  const [reported, setReported] = useState(false);
  const submitReport = useMutation({
    mutationFn: () =>
      api<SalaryRow>("/salary/report", {
        method: "POST",
        body: {
          ...report,
          salary_min: Number(report.salary_min),
          salary_max: Number(report.salary_max),
        },
      }),
    onSuccess: () => setReported(true),
  });

  const practiceNegotiation = useMutation({
    mutationFn: async () => {
      const session = await api<Session>("/sessions", {
        method: "POST",
        body: { session_type: "salary_negotiation", language: user?.target_language ?? "en" },
      });
      return api<Session>(`/sessions/${session.id}/questions`, { method: "POST", body: { count: 6 } });
    },
    onSuccess: (session) => {
      startInterview(session.id, session.question_set ?? []);
      navigate(`/interview/${session.id}`);
    },
  });

  return (
    <div className="mx-auto max-w-4xl space-y-5">
      <div>
        <h1 className="text-2xl font-bold">{t("salary.title")}</h1>
        <p className="mt-1 text-sm text-slate-500">{t("salary.subtitle")}</p>
      </div>

      <Card>
        <CardContent className="pt-5">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <Label>{t("salary.role")}</Label>
              <Select value={role} onChange={(e) => setRole(e.target.value)}>
                {(roles.data ?? [role]).map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>{t("salary.country")}</Label>
              <Select value={country} onChange={(e) => setCountry(e.target.value)}>
                {COUNTRIES.map((c) => (
                  <option key={c} value={c}>
                    {t(`onboarding.countries.${c}`)}
                  </option>
                ))}
              </Select>
            </div>
            <div>
              <Label>{t("salary.band")}</Label>
              <Select value={band} onChange={(e) => setBand(e.target.value)}>
                {BANDS.map((b) => (
                  <option key={b} value={b}>
                    {t(`salary.bands.${b}`)}
                  </option>
                ))}
              </Select>
            </div>
          </div>

          <div className="mt-6 space-y-6">
            {rows.isLoading && <p className="text-sm text-slate-400">{t("common.loading")}</p>}
            {rows.data?.length === 0 && (
              <p className="text-sm text-slate-500">{t("salary.noData")}</p>
            )}
            {(rows.data ?? []).map((row) => (
              <div key={row.id} className="rounded-lg border border-slate-200 p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-slate-800">
                    {row.role_title}
                    <span className="ms-2 text-xs text-slate-400">
                      {t(`salary.bands.${row.experience_band ?? "mid"}`)} · {t("salary.monthly")}
                    </span>
                  </p>
                  <Badge variant={row.source === "user_report" ? "success" : "neutral"}>
                    {row.source === "user_report" ? "community" : "estimate"}
                  </Badge>
                </div>
                <RangeBar row={row} />
                {row.includes_benefits && (
                  <p className="mt-2 text-xs text-slate-500">
                    {t("salary.benefits")}:{" "}
                    {row.includes_benefits
                      .split(",")
                      .map((b) => t(`salary.benefitsLabels.${b.trim()}`, b.trim()))
                      .join(" · ")}
                  </p>
                )}
              </div>
            ))}
          </div>

          <p className="mt-4 flex items-start gap-1.5 text-xs text-slate-400">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            {t("salary.disclaimer")}
          </p>

          <Button className="mt-4" onClick={() => practiceNegotiation.mutate()} disabled={practiceNegotiation.isPending}>
            <HandCoins className="h-4 w-4" />
            {practiceNegotiation.isPending ? t("prep.generating") : t("salary.practice")}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t("salary.reportTitle")}</CardTitle>
          <p className="text-sm text-slate-500">{t("salary.reportHint")}</p>
        </CardHeader>
        <CardContent>
          {reported ? (
            <p className="text-sm font-medium text-emerald-700">{t("salary.reported")}</p>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <div>
                <Label>{t("salary.role")}</Label>
                <Input
                  value={report.role_title}
                  onChange={(e) => setReport({ ...report, role_title: e.target.value })}
                />
              </div>
              <div>
                <Label>{t("salary.country")}</Label>
                <Select
                  value={report.country}
                  onChange={(e) => setReport({ ...report, country: e.target.value })}
                >
                  {COUNTRIES.map((c) => (
                    <option key={c} value={c}>
                      {t(`onboarding.countries.${c}`)}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>{t("salary.band")}</Label>
                <Select
                  value={report.experience_band}
                  onChange={(e) => setReport({ ...report, experience_band: e.target.value })}
                >
                  {[...BANDS, "executive"].map((b) => (
                    <option key={b} value={b}>
                      {t(`salary.bands.${b}`)}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label>{t("salary.min")}</Label>
                <Input
                  type="number"
                  min={0}
                  value={report.salary_min}
                  onChange={(e) => setReport({ ...report, salary_min: e.target.value })}
                />
              </div>
              <div>
                <Label>{t("salary.max")}</Label>
                <Input
                  type="number"
                  min={0}
                  value={report.salary_max}
                  onChange={(e) => setReport({ ...report, salary_max: e.target.value })}
                />
              </div>
              <div>
                <Label>{t("salary.currency")}</Label>
                <Select
                  value={report.currency}
                  onChange={(e) => setReport({ ...report, currency: e.target.value })}
                >
                  {["USD", "AED", "SAR", "EGP", "JOD", "KWD", "LBP"].map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="sm:col-span-2 lg:col-span-3">
                {submitReport.isError && (
                  <p className="mb-2 text-sm text-red-600">{(submitReport.error as Error).message}</p>
                )}
                <Button
                  disabled={!report.role_title || !report.salary_min || !report.salary_max || submitReport.isPending}
                  onClick={() => submitReport.mutate()}
                >
                  {t("salary.submitReport")}
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
