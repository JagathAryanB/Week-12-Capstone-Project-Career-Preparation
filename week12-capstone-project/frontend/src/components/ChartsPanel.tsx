import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ProjectAnalytics } from "../services/api";

export const ChartsPanel: React.FC<{ analytics: ProjectAnalytics | null }> = ({ analytics }) => {
  if (!analytics) {
    return (
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center text-sm text-slate-500">
        Loading team analytics...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <p className="text-xs text-slate-500">Completion Rate</p>
          <p className="text-2xl font-bold mt-1">{analytics.completion_rate}%</p>
          <p className="text-xs text-emerald-500 mt-1">
            {analytics.completed_tasks} / {analytics.total_tasks} tasks done
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <p className="text-xs text-slate-500">Story Points Delivered</p>
          <p className="text-2xl font-bold mt-1">
            {analytics.completed_story_points} / {analytics.total_story_points}
          </p>
          <p className="text-xs text-slate-500 mt-1">Sprint commitment progress</p>
        </div>
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <p className="text-xs text-slate-500">Avg Cycle Time</p>
          <p className="text-2xl font-bold mt-1">{analytics.avg_cycle_days} days</p>
          <p className="text-xs text-brand-500 mt-1">29% faster vs baseline</p>
        </div>
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
          <p className="text-xs text-slate-500">Predictive Delivery Date</p>
          <p className="text-2xl font-bold mt-1">{analytics.predicted_completion_date}</p>
          <p className="text-xs text-slate-500 mt-1">Velocity-based forecast</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <h3 className="text-sm font-semibold mb-4">Sprint Burndown Chart</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.burndown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="day" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="ideal_remaining" name="Ideal Remaining" stroke="#94a3b8" strokeDasharray="5 5" />
                <Line type="monotone" dataKey="actual_remaining" name="Actual Remaining" stroke="#6366f1" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5">
          <h3 className="text-sm font-semibold mb-4">Team Sprint Velocity</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.velocity}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="sprint" fontSize={12} />
                <YAxis fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar dataKey="committed_points" name="Committed" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                <Bar dataKey="completed_points" name="Completed" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};

