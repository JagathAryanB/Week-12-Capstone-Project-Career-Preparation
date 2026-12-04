import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { AppDispatch, RootState } from "../store";
import { Language, t } from "../services/i18n";
import { setLanguage, toggleTheme } from "../store/uiSlice";

export const SettingsPage: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { user } = useSelector((s: RootState) => s.auth);
  const { theme, language } = useSelector((s: RootState) => s.ui);

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t(language, "settings")}</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your account profile, theme preference, and localization settings.
        </p>
      </div>

      <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4">
        <h2 className="text-sm font-semibold">Profile</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-xs text-slate-500">Full Name</p>
            <p className="font-medium mt-0.5">{user?.full_name}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Username</p>
            <p className="font-medium mt-0.5">@{user?.username}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Email</p>
            <p className="font-medium mt-0.5">{user?.email}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Role</p>
            <p className="font-medium mt-0.5 capitalize">{user?.role}</p>
          </div>
        </div>
      </div>

      <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4">
        <h2 className="text-sm font-semibold">Appearance & Internationalization (i18n)</h2>
        <div className="flex items-center justify-between">
          <span className="text-sm">Theme</span>
          <button
            type="button"
            onClick={() => dispatch(toggleTheme())}
            className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold"
          >
            {theme === "dark" ? t(language, "darkMode") : t(language, "lightMode")}
          </button>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-sm">{t(language, "language")}</span>
          <select
            value={language}
            onChange={(e) => dispatch(setLanguage(e.target.value as Language))}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
          >
            <option value="en">English (EN)</option>
            <option value="es">Español (ES)</option>
            <option value="fr">Français (FR)</option>
          </select>
        </div>
      </div>
    </div>
  );
};

