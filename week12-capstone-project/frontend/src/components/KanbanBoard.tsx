import React, { useState } from "react";
import { Calendar, GripVertical, MessageSquare, Plus } from "lucide-react";
import { TaskItem, TaskStatus } from "../services/api";
import { Language, t } from "../services/i18n";

const COLUMNS: { id: TaskStatus; accent: string }[] = [
  { id: "backlog", accent: "border-t-slate-400" },
  { id: "todo", accent: "border-t-sky-500" },
  { id: "in_progress", accent: "border-t-amber-500" },
  { id: "review", accent: "border-t-purple-500" },
  { id: "done", accent: "border-t-emerald-500" },
];

const PRIORITY_STYLES: Record<string, string> = {
  urgent: "bg-rose-500/15 text-rose-600 dark:text-rose-400",
  high: "bg-amber-500/15 text-amber-600 dark:text-amber-400",
  medium: "bg-sky-500/15 text-sky-600 dark:text-sky-400",
  low: "bg-slate-500/15 text-slate-600 dark:text-slate-400",
};

interface KanbanBoardProps {
  tasks: TaskItem[];
  language: Language;
  onMoveTask: (taskId: number, status: TaskStatus, position: number) => void;
  onSelectTask: (task: TaskItem) => void;
  onQuickAdd: (status: TaskStatus) => void;
}

export const KanbanBoard: React.FC<KanbanBoardProps> = ({
  tasks,
  language,
  onMoveTask,
  onSelectTask,
  onQuickAdd,
}) => {
  const [draggedTaskId, setDraggedTaskId] = useState<number | null>(null);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
      {COLUMNS.map((col) => {
        const colTasks = tasks.filter((task) => task.status === col.id);
        return (
          <section
            key={col.id}
            aria-label={t(language, col.id)}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (draggedTaskId !== null) {
                onMoveTask(draggedTaskId, col.id, colTasks.length);
                setDraggedTaskId(null);
              }
            }}
            className={`rounded-2xl bg-slate-100/70 dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 border-t-4 ${col.accent} p-3 flex flex-col min-h-[420px]`}
          >
            <div className="flex items-center justify-between mb-3 px-1">
              <div className="flex items-center gap-2">
                <h3 className="text-sm font-semibold">{t(language, col.id)}</h3>
                <span className="text-xs px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 font-medium">
                  {colTasks.length}
                </span>
              </div>
              <button
                type="button"
                aria-label={`Add task to ${col.id}`}
                onClick={() => onQuickAdd(col.id)}
                className="p-1 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-800 text-slate-500"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2.5 flex-1">
              {colTasks.map((task) => (
                <article
                  key={task.id}
                  draggable
                  onDragStart={() => setDraggedTaskId(task.id)}
                  onClick={() => onSelectTask(task)}
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") onSelectTask(task);
                  }}
                  className="rounded-xl bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-3 shadow-sm hover:border-brand-500 transition cursor-pointer"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span
                      className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                        PRIORITY_STYLES[task.priority] || PRIORITY_STYLES.medium
                      }`}
                    >
                      {task.priority}
                    </span>
                    <GripVertical className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  </div>

                  <h4 className="text-sm font-semibold mt-2 leading-snug">{task.title}</h4>

                  {task.tags?.length > 0 && (
                    <div className="flex flex-wrap gap-1 mt-2">
                      {task.tags.map((tag) => (
                        <span
                          key={tag}
                          className="text-[10px] px-1.5 py-0.5 rounded bg-brand-50 dark:bg-brand-900/30 text-brand-700 dark:text-indigo-300"
                        >
                          #{tag}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="flex items-center justify-between mt-3 pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-500">
                    <span className="font-medium">{task.story_points} pts</span>
                    <div className="flex items-center gap-2">
                      {task.due_date && (
                        <span className="flex items-center gap-1">
                          <Calendar className="w-3 h-3" />
                          {task.due_date}
                        </span>
                      )}
                      <MessageSquare className="w-3 h-3" />
                    </div>
                  </div>
                </article>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
};

