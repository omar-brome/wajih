import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { api } from "@/lib/api";
import { useAuth } from "@/store/auth";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent } from "@/components/ui/card";
import type { User } from "@/types";

export function AuthShell({ children, title }: { children: React.ReactNode; title: string }) {
  const { t, i18n } = useTranslation();
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-sand-50 px-4">
      <button
        onClick={() => i18n.changeLanguage(i18n.language === "ar" ? "en" : "ar")}
        className="absolute top-4 end-4 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-semibold"
      >
        {i18n.language === "ar" ? "EN" : "عربي"}
      </button>
      <div className="mb-6 text-center">
        <div className="mx-auto mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-700 font-serif text-3xl text-white">
          و
        </div>
        <h1 className="text-2xl font-bold text-slate-900">
          Wajih <span className="font-arabic text-brand-700">وجيه</span>
        </h1>
        <p className="mt-1 max-w-sm text-sm text-slate-500">{t("app.tagline")}</p>
      </div>
      <Card className="w-full max-w-sm">
        <CardContent className="pt-5">
          <h2 className="mb-4 text-lg font-semibold">{title}</h2>
          {children}
        </CardContent>
      </Card>
    </div>
  );
}

export default function Login() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const setAuth = useAuth((s) => s.setAuth);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await api<{ token: string; user: User }>("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      setAuth(res.token, res.user);
      navigate(res.user.country ? "/" : "/onboarding");
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell title={t("auth.welcome")}>
      <form onSubmit={submit} className="space-y-4">
        <div>
          <Label htmlFor="email">{t("auth.email")}</Label>
          <Input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} dir="ltr" />
        </div>
        <div>
          <Label htmlFor="password">{t("auth.password")}</Label>
          <Input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)} dir="ltr" />
        </div>
        {error && <p className="text-sm text-red-600">{error}</p>}
        <Button type="submit" className="w-full" disabled={busy}>
          {t("auth.login")}
        </Button>
        <p className="text-center text-sm text-slate-500">
          {t("auth.noAccount")}{" "}
          <Link to="/register" className="font-medium text-brand-700 hover:underline">
            {t("auth.register")}
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}
