import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { BarChart3, BookOpenText, LayoutDashboard, LogOut } from "lucide-react";
import { useAuth } from "@/store/auth";
import { cn } from "@/lib/utils";

function LanguageToggle() {
  const { i18n } = useTranslation();
  const isArabic = i18n.language === "ar";
  return (
    <button
      onClick={() => i18n.changeLanguage(isArabic ? "en" : "ar")}
      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
      aria-label="Switch language"
    >
      {isArabic ? "EN" : "عربي"}
    </button>
  );
}

export default function Layout() {
  const { t } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const links = [
    { to: "/", label: t("nav.dashboard"), icon: LayoutDashboard },
    { to: "/questions", label: t("nav.questions"), icon: BookOpenText },
    { to: "/salary", label: t("nav.salary"), icon: BarChart3 },
  ];

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-4">
          <Link to="/" className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-700 font-serif text-lg text-white">
              و
            </span>
            <span className="text-lg font-bold text-slate-900">
              Wajih <span className="font-arabic text-brand-700">وجيه</span>
            </span>
          </Link>
          <nav className="hidden items-center gap-1 sm:flex">
            {links.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                end={to === "/"}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium",
                    isActive ? "bg-brand-50 text-brand-800" : "text-slate-600 hover:bg-slate-100",
                  )
                }
              >
                <Icon className="h-4 w-4" />
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-2">
            <LanguageToggle />
            {user && (
              <button
                onClick={() => {
                  logout();
                  navigate("/login");
                }}
                className="flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm text-slate-500 hover:bg-slate-100"
                title={t("nav.logout")}
              >
                <LogOut className="h-4 w-4" />
                <span className="hidden md:inline">{t("nav.logout")}</span>
              </button>
            )}
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
      <nav className="sticky bottom-0 z-20 flex border-t border-slate-200 bg-white sm:hidden">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "flex flex-1 flex-col items-center gap-0.5 py-2 text-xs",
                isActive ? "text-brand-700" : "text-slate-500",
              )
            }
          >
            <Icon className="h-5 w-5" />
            {label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
