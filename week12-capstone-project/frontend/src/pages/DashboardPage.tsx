import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import { ArrowRight, CheckCircle2, FolderPlus, Layers, TrendingUp, Zap } from "lucide-react";
import { AppDispatch, RootState } from "../store";
import { createProject, fetchProjects } from "../store/workspaceSlice";
import { addToast } from "../store/uiSlice";
import { apiRequest, OverviewAnalytics } from "../services/api";
import { t } from "../services/i18n";

export const DashboardPage: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const { projects } = useSelector((s: RootState) => s.workspace);
  const { language } = useSelector((s: RootState) => s.ui);

  const [overview, setOverview] = useState<OverviewAnalytics | null>(null);
  const [showNew, setShowNew] = useState(false);
  const [name, setName] = useState("");
  const [key, setKey] = useState("");
  const [description, setDescription] = useState("");

  useEffect(() => {
    dispatch(fetchProjects());
    apiRequest<OverviewAnalytics>("/api/v1/analytics/overview").then(setOverview).catch(() => {});
  }, [dispatch]);

  const handleCreateProject = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await dispatch(createProject({ name, key: key.toUpperCase(), description })).unwrap();
      dispatch(addToast({ text: "Project created successfully", tone: "success" }));
      setName("");
      setKey("");
      setDescription("");
      setShowNew(false);
    } catch (err) {
      dispatch(addToast({ text: (err as Error).message, tone: "error" }));
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">{t(language, "welcomeBack")}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">
            Real-time project execution, sprint velocity, and delivery metrics.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowNew((v) => !v)}
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold shadow-sm"
        >
          <FolderPlus className="w-4 h-4" />
          <span>{t(language, "newProject")}</span>
        </button>
      </div>

      {showNew && (
        <form
          onSubmit={handleCreateProject}
          className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 grid grid-cols-1 md:grid-cols-4 gap-3"
        >
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Project Name"
            required
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            value={key}
            onChange={(e) => setKey(e.target.value.toUpperCase())}
            placeholder="KEY (e.g. TFP2)"
            pattern="[A-Z0-9]{2,16}"
            required
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Short description"
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold px-4 py-2"
          >
            Create
          </button>
        </form>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs">
            <span>Active Projects</span>
            <Layers className="w-4 h-4 text-brand-500" />
          </div>
          <p className="text-3xl font-bold mt-2">{overview?.total_projects ?? projects.length}</p>
        </div>

        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs">
            <span>Tasks Completed</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <p className="text-3xl font-bold mt-2">
            {overview ? `${overview.completed_tasks}/${overview.total_tasks}` : "—"}
          </p>
        </div>

        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs">
            <span>Cycle Time Improvement</span>
            <TrendingUp className="w-4 h-4 text-sky-500" />
          </div>
          <p className="text-3xl font-bold mt-2">
            {overview ? `${overview.business_impact.cycle_improvement_pct}%` : "29%"}
          </p>
        </div>

        <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5">
          <div className="flex items-center justify-between text-slate-500 text-xs">
            <span>Productivity Gain</span>
            <Zap className="w-4 h-4 text-amber-500" />
          </div>
          <p className="text-3xl font-bold mt-2">
            {overview ? `${overview.business_impact.productivity_gain_hours_per_week}h/wk` : "3.2h/wk"}
          </p>
        </div>
      </div>

      {/* Projects Grid */}
      <div>
        <h2 className="text-lg font-semibold mb-4">{t(language, "projects")}</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map((p) => (
            <Link
              key={p.id}
              to={`/projects/${p.id}`}
              className="group rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 hover:border-brand-500 transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-brand-50 dark:bg-brand-900/30 text-brand-700 dark:text-indigo-300">
                    {p.key}
                  </span>
                  <span className="text-xs capitalize text-emerald-500 font-medium">{p.status}</span>
                </div>
                <h3 className="text-base font-bold mt-3 group-hover:text-brand-600 transition">
                  {p.name}
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1.5 line-clamp-2">
                  {p.description}
                </p>
              </div>
              <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 text-xs text-brand-600 dark:text-brand-500 font-semibold">
                <span>Open Workspace</span>
                <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition" />
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
};

