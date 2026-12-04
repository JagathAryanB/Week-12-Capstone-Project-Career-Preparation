import React from "react";
import { TaskItem } from "../services/api";

interface GanttTimelineProps {
  tasks: TaskItem[];
  onSelectTask: (task: TaskItem) => void;
}

export const GanttTimeline: React.FC<GanttTimelineProps> = ({ tasks, onSelectTask }) => {
  const datedTasks = tasks.filter((t) => t.start_date || t.due_date);

  if (datedTasks.length === 0) {
    return (
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-8 text-center text-sm text-slate-500">
        Add start or due dates to tasks to visualize them on the Gantt timeline.
      </div>
    );
  }

  const timestamps = datedTasks.flatMap((t) => [
    t.start_date ? new Date(t.start_date).getTime() : new Date(t.due_date!).getTime() - 3 * 86400000,
    t.due_date ? new Date(t.due_date).getTime() : new Date(t.start_date!).getTime() + 3 * 86400000,
  ]);
  const minTs = Math.min(...timestamps);
  const maxTs = Math.max(...timestamps, minTs + 86400000);
  const span = maxTs - minTs;

  const statusColor: Record<string, string> = {
    done: "bg-emerald-500",
    review: "bg-purple-500",
    in_progress: "bg-amber-500",
    todo: "bg-sky-500",
    backlog: "bg-slate-400",
  };

  return (
    <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 overflow-x-auto">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-base font-semibold">Project Gantt Timeline</h3>
        <span className="text-xs text-slate-500">
          {new Date(minTs).toISOString().slice(0, 10)} → {new Date(maxTs).toISOString().slice(0, 10)}
        </span>
      </div>

      <div className="space-y-3 min-w-[640px]">
        {datedTasks.map((task) => {
          const start = task.start_date
            ? new Date(task.start_date).getTime()
            : new Date(task.due_date!).getTime() - 3 * 86400000;
          const end = task.due_date
            ? new Date(task.due_date).getTime()
            : new Date(task.start_date!).getTime() + 3 * 86400000;
          const leftPct = Math.max(0, ((start - minTs) / span) * 100);
          const widthPct = Math.max(8, ((Math.max(end, start + 86400000) - start) / span) * 100);

          return (
            <div key={task.id} className="grid grid-cols-12 items-center gap-3">
              <button
                type="button"
                onClick={() => onSelectTask(task)}
                className="col-span-4 text-left text-xs font-medium truncate hover:text-brand-600"
              >
                {task.title}
              </button>
              <div className="col-span-8 h-7 bg-slate-100 dark:bg-slate-800 rounded-lg relative overflow-hidden">
                <div
                  onClick={() => onSelectTask(task)}
                  style={{ left: `${leftPct}%`, width: `${Math.min(100 - leftPct, widthPct)}%` }}
                  className={`absolute top-1 bottom-1 rounded-md ${
                    statusColor[task.status] || "bg-brand-600"
                  } text-white text-[10px] font-semibold px-2 flex items-center truncate cursor-pointer`}
                >
                  {task.status.replace("_", " ")} • {task.story_points}pt
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

