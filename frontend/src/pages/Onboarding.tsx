import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { FileUp, Check } from "lucide-react";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import type { User } from "@/types";

const COUNTRIES = ["lb", "sa", "ae", "eg", "jo", "kw", "qa", "bh", "om"];
const LANGUAGES = ["ar", "en", "fr"];
const INDUSTRIES: { slug: string; en: string; ar: string }[] = [
  { slug: "banking", en: "Banking & Finance", ar: "المصارف والمالية" },
  { slug: "telecom", en: "Telecom", ar: "الاتصالات" },
  { slug: "oil_gas", en: "Oil & Gas", ar: "النفط والغاز" },
  { slug: "tech", en: "Tech", ar: "التقنية" },
  { slug: "retail", en: "Retail", ar: "التجزئة" },
  { slug: "ecommerce", en: "E-commerce", ar: "التجارة الإلكترونية" },
  { slug: "aviation", en: "Aviation", ar: "الطيران" },
  { slug: "government", en: "Government", ar: "القطاع الحكومي" },
  { slug: "fmcg", en: "FMCG", ar: "السلع الاستهلاكية" },
  { slug: "construction", en: "Construction", ar: "الإنشاءات" },
  { slug: "logistics", en: "Logistics", ar: "الخدمات اللوجستية" },
  { slug: "hospitality", en: "Hospitality", ar: "الضيافة" },
  { slug: "healthcare", en: "Healthcare", ar: "الرعاية الصحية" },
  { slug: "consulting", en: "Consulting", ar: "الاستشارات" },
  { slug: "education", en: "Education", ar: "التعليم" },
  { slug: "media", en: "Media", ar: "الإعلام" },
];

async function extractPdfText(file: File): Promise<string> {
  const pdfjsLib = await import("pdfjs-dist");
  const workerUrl = (await import("pdfjs-dist/build/pdf.worker.min.mjs?url")).default;
  pdfjsLib.GlobalWorkerOptions.workerSrc = workerUrl;
  const data = await file.arrayBuffer();
  const pdf = await pdfjsLib.getDocument({ data }).promise;
  const pages: string[] = [];
  for (let i = 1; i <= pdf.numPages; i++) {
    const page = await pdf.getPage(i);
    const content = await page.getTextContent();
    pages.push(content.items.map((item) => ("str" in item ? item.str : "")).join(" "));
  }
  return pages.join("\n\n").replace(/\s{3,}/g, " ").trim();
}

export default function Onboarding() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { user, setUser } = useAuth();
  const fileInput = useRef<HTMLInputElement>(null);

  const [step, setStep] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    country: user?.country ?? "lb",
    native_language: user?.native_language ?? "ar",
    target_language: user?.target_language ?? "en",
    experience_years: user?.experience_years ?? 3,
    current_role: user?.current_role ?? "",
    target_role: user?.target_role ?? "",
  });
  const [cvText, setCvText] = useState("");
  const [cvBusy, setCvBusy] = useState(false);
  const [industries, setIndustries] = useState<string[]>(user?.target_industries ?? []);
  const [companies, setCompanies] = useState("");

  const isAr = i18n.language === "ar";

  async function onPickCv(file: File | null) {
    if (!file) return;
    setCvBusy(true);
    setError("");
    try {
      setCvText(await extractPdfText(file));
    } catch {
      setError("Could not read this PDF — try another file.");
    } finally {
      setCvBusy(false);
    }
  }

  async function finish() {
    setBusy(true);
    setError("");
    try {
      const updated = await api<User>("/auth/me", {
        method: "PATCH",
        body: {
          ...form,
          experience_years: Number(form.experience_years),
          target_industries: industries,
          target_companies: companies
            .split(/[,،]/)
            .map((c) => c.trim())
            .filter(Boolean),
          ...(cvText ? { cv_text: cvText } : {}),
        },
      });
      setUser(updated);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-xl flex-col justify-center px-4 py-10">
      <h1 className="mb-1 text-2xl font-bold">{t("onboarding.title")}</h1>
      <p className="mb-4 text-sm text-slate-500">{t("onboarding.step", { n: step })}</p>
      <Progress value={(step / 3) * 100} className="mb-6" />

      <Card>
        <CardContent className="space-y-4 pt-5">
          {step === 1 && (
            <>
              <h2 className="font-semibold">{t("onboarding.basics")}</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label>{t("onboarding.country")}</Label>
                  <Select
                    value={form.country}
                    onChange={(e) => setForm({ ...form, country: e.target.value })}
                  >
                    {COUNTRIES.map((c) => (
                      <option key={c} value={c}>
                        {t(`onboarding.countries.${c}`)}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <Label>{t("onboarding.experienceYears")}</Label>
                  <Input
                    type="number"
                    min={0}
                    max={50}
                    value={form.experience_years}
                    onChange={(e) => setForm({ ...form, experience_years: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <Label>{t("onboarding.nativeLanguage")}</Label>
                  <Select
                    value={form.native_language}
                    onChange={(e) => setForm({ ...form, native_language: e.target.value })}
                  >
                    {LANGUAGES.map((l) => (
                      <option key={l} value={l}>
                        {t(`onboarding.languages.${l}`)}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <Label>{t("onboarding.targetLanguage")}</Label>
                  <Select
                    value={form.target_language}
                    onChange={(e) => setForm({ ...form, target_language: e.target.value })}
                  >
                    {LANGUAGES.map((l) => (
                      <option key={l} value={l}>
                        {t(`onboarding.languages.${l}`)}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>
              <div>
                <Label>{t("onboarding.currentRole")}</Label>
                <Input
                  value={form.current_role}
                  onChange={(e) => setForm({ ...form, current_role: e.target.value })}
                  placeholder="Senior Accountant"
                />
              </div>
              <div>
                <Label>{t("onboarding.targetRole")}</Label>
                <Input
                  value={form.target_role}
                  onChange={(e) => setForm({ ...form, target_role: e.target.value })}
                  placeholder="Finance Manager"
                />
              </div>
              <Button className="w-full" onClick={() => setStep(2)}>
                {t("common.next")}
              </Button>
            </>
          )}

          {step === 2 && (
            <>
              <h2 className="font-semibold">{t("onboarding.cvTitle")}</h2>
              <p className="text-sm text-slate-500">{t("onboarding.cvHint")}</p>
              <input
                ref={fileInput}
                type="file"
                accept="application/pdf"
                className="hidden"
                onChange={(e) => onPickCv(e.target.files?.[0] ?? null)}
              />
              <Button
                variant="outline"
                className="w-full"
                disabled={cvBusy}
                onClick={() => fileInput.current?.click()}
              >
                <FileUp className="h-4 w-4" />
                {cvBusy ? t("common.loading") : t("onboarding.cvButton")}
              </Button>
              {cvText && (
                <p className="flex items-center gap-2 text-sm text-emerald-700">
                  <Check className="h-4 w-4" />
                  {t("onboarding.cvExtracted", { chars: cvText.length })}
                </p>
              )}
              <div className="flex gap-2">
                <Button variant="ghost" className="flex-1" onClick={() => setStep(1)}>
                  {t("common.back")}
                </Button>
                <Button className="flex-1" onClick={() => setStep(3)}>
                  {cvText ? t("common.next") : t("onboarding.cvSkip")}
                </Button>
              </div>
            </>
          )}

          {step === 3 && (
            <>
              <h2 className="font-semibold">{t("onboarding.targetsTitle")}</h2>
              <div>
                <Label>{t("onboarding.industries")}</Label>
                <div className="flex flex-wrap gap-2">
                  {INDUSTRIES.map(({ slug, en, ar }) => {
                    const active = industries.includes(slug);
                    return (
                      <button
                        key={slug}
                        type="button"
                        onClick={() =>
                          setIndustries(
                            active ? industries.filter((i) => i !== slug) : [...industries, slug],
                          )
                        }
                        className={cn(
                          "rounded-full border px-3 py-1.5 text-sm",
                          active
                            ? "border-brand-600 bg-brand-50 font-medium text-brand-800"
                            : "border-slate-300 bg-white text-slate-600 hover:bg-slate-50",
                        )}
                      >
                        {isAr ? ar : en}
                      </button>
                    );
                  })}
                </div>
              </div>
              <div>
                <Label>
                  {t("onboarding.companies")}{" "}
                  <span className="text-slate-400">({t("common.optional")})</span>
                </Label>
                <Input
                  value={companies}
                  onChange={(e) => setCompanies(e.target.value)}
                  placeholder={t("onboarding.companiesHint")}
                />
              </div>
              {error && <p className="text-sm text-red-600">{error}</p>}
              <div className="flex gap-2">
                <Button variant="ghost" className="flex-1" onClick={() => setStep(2)}>
                  {t("common.back")}
                </Button>
                <Button className="flex-1" disabled={busy} onClick={finish}>
                  {t("onboarding.finish")}
                </Button>
              </div>
            </>
          )}
          {error && step !== 3 && <p className="text-sm text-red-600">{error}</p>}
        </CardContent>
      </Card>
    </div>
  );
}
