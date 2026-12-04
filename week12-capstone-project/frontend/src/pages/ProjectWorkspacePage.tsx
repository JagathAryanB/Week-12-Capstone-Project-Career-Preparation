import React, { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import {
  BarChart3,
  Download,
  FileText,
  Kanban,
  ListFilter,
  Plus,
  Search,
  Sparkles,
  Workflow,
} from "lucide-react";
import { AppDispatch, RootState } from "../store";
import {
  createTask,
  deleteTask,
  fetchTasks,
  moveTask,
  removeTaskFromSocket,
  upsertTaskFromSocket,
} from "../store/workspaceSlice";
import { addToast } from "../store/uiSlice";
import {
  apiRequest,
  DocumentPage,
  downloadProtectedFile,
  Project,
  ProjectAnalytics,
  TaskItem,
  TaskStatus,
  WorkflowRule,
} from "../services/api";
import { connectProjectSocket } from "../services/ws";
import { t } from "../services/i18n";
import { KanbanBoard } from "../components/KanbanBoard";
import { GanttTimeline } from "../components/GanttTimeline";
import { ChartsPanel } from "../components/ChartsPanel";
import { TaskModal } from "../components/TaskModal";

type WorkspaceTab = "kanban" | "gantt" | "list" | "analytics" | "docs" | "workflows";

export const ProjectWorkspacePage: React.FC = () => {
  const { projectId } = useParams();
  const pid = Number(projectId || 1);
  const dispatch = useDispatch<AppDispatch>();
  const { tasks } = useSelector((s: RootState) => s.workspace);
  const { language } = useSelector((s: RootState) => s.ui);

  const [project, setProject] = useState<Project | null>(null);
  const [tab, setTab] = useState<WorkspaceTab>("kanban");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [selectedTask, setSelectedTask] = useState<TaskItem | null>(null);
  const [analytics, setAnalytics] = useState<ProjectAnalytics | null>(null);
  const [docs, setDocs] = useState<DocumentPage[]>([]);
  const [workflows, setWorkflows] = useState<WorkflowRule[]>([]);

  // Quick add task form
  const [showAddTask, setShowAddTask] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newStatus, setNewStatus] = useState<TaskStatus>("todo");
  const [newPriority, setNewPriority] = useState("medium");
  const [newPoints, setNewPoints] = useState(3);

  // Collaborative doc editor
  const [docContent, setDocContent] = useState("");

  // Workflow creator
  const [wfName, setWfName] = useState("");
  const [wfTrigger, setWfTrigger] = useState<TaskStatus>("done");
  const [wfValue, setWfValue] = useState("verified");

  useEffect(() => {
    apiRequest<Project>(`/api/v1/projects/${pid}`).then(setProject).catch(() => {});
    dispatch(fetchTasks({ projectId: pid }));
    apiRequest<DocumentPage[]>(`/api/v1/projects/${pid}/documents`)
      .then((list) => {
        setDocs(list);
        if (list[0]) setDocContent(list[0].content);
      })
      .catch(() => {});
    apiRequest<WorkflowRule[]>(`/api/v1/projects/${pid}/workflows`).then(setWorkflows).catch(() => {});
  }, [pid, dispatch]);

  useEffect(() => {
    if (tab === "analytics") {
      apiRequest<ProjectAnalytics>(`/api/v1/analytics/projects/${pid}`).then(setAnalytics).catch(() => {});
    }
  }, [tab, pid, tasks]);

  useEffect(() => {
    const ws = connectProjectSocket(pid, (payload) => {
      if (
        (payload.event === "task_created" ||
          payload.event === "task_updated" ||
          payload.event === "task_moved") &&
        payload.task
      ) {
        dispatch(upsertTaskFromSocket(payload.task as TaskItem));
      } else if (payload.event === "task_deleted" && typeof payload.task_id === "number") {
        dispatch(removeTaskFromSocket(payload.task_id));
      } else if (payload.event === "document_updated" && payload.document) {
        const updated = payload.document as DocumentPage;
        setDocs((prev) => [updated, ...prev.filter((d) => d.id !== updated.id)]);
        setDocContent(updated.content);
      }
    });
    return () => ws?.close();
  }, [pid, dispatch]);

  useEffect(() => {
    const handle = setTimeout(() => {
      dispatch(
        fetchTasks({
          projectId: pid,
          search: search || undefined,
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
        })
      );
    }, 200);
    return () => clearTimeout(handle);
  }, [pid, search, statusFilter, priorityFilter, dispatch]);

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newTitle.trim().length < 2) return;
    await dispatch(
      createTask({
        project_id: pid,
        title: newTitle,
        description: "",
        status: newStatus,
        priority: newPriority,
        story_points: newPoints,
        tags: [],
      })
    );
    setNewTitle("");
    setShowAddTask(false);
    dispatch(addToast({ text: "Task created", tone: "success" }));
  };

  const handleSaveDoc = async () => {
    if (!docs[0]) return;
    const updated = await apiRequest<DocumentPage>(`/api/v1/projects/${pid}/documents/${docs[0].id}`, {
      method: "PATCH",
      body: JSON.stringify({ content: docContent }),
    });
    setDocs([updated]);
    dispatch(addToast({ text: "Collaborative document synced", tone: "success" }));
  };

  const handleCreateWorkflow = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!wfName.trim()) return;
    const rule = await apiRequest<WorkflowRule>(`/api/v1/projects/${pid}/workflows`, {
      method: "POST",
      body: JSON.stringify({
        name: wfName,
        trigger_status: wfTrigger,
        action_type: "add_tag",
        action_value: wfValue,
      }),
    });
    setWorkflows((prev) => [...prev, rule]);
    setWfName("");
    dispatch(addToast({ text: "Workflow rule active", tone: "success" }));
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-brand-50 dark:bg-brand-900/30 text-brand-700 dark:text-indigo-300">
              {project?.key || "TFP"}
            </span>
            <h1 className="text-2xl font-bold">{project?.name || "Project Workspace"}</h1>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{project?.description}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => downloadProtectedFile(`/api/v1/projects/${pid}/export/csv`, `${project?.key || "tasks"}.csv`)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <Download className="w-3.5 h-3.5" />
            <span>{t(language, "exportCsv")}</span>
          </button>
          <button
            type="button"
            onClick={() => downloadProtectedFile(`/api/v1/projects/${pid}/export/pdf`, `${project?.key || "report"}.pdf`)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <Download className="w-3.5 h-3.5" />
            <span>{t(language, "exportPdf")}</span>
          </button>
          <button
            type="button"
            onClick={() => setShowAddTask((v) => !v)}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold"
          >
            <Plus className="w-4 h-4" />
            <span>{t(language, "newTask")}</span>
          </button>
        </div>
      </div>

      {showAddTask && (
        <form
          onSubmit={handleCreateTask}
          className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-4 grid grid-cols-1 md:grid-cols-5 gap-3"
        >
          <input
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Task title..."
            required
            className="md:col-span-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
          />
          <select
            value={newStatus}
            onChange={(e) => setNewStatus(e.target.value as TaskStatus)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="backlog">Backlog</option>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="review">Review</option>
            <option value="done">Done</option>
          </select>
          <select
            value={newPriority}
            onChange={(e) => setNewPriority(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
          >
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
          <div className="flex gap-2">
            <input
              type="number"
              min={1}
              max={21}
              value={newPoints}
              onChange={(e) => setNewPoints(Number(e.target.value))}
              className="w-20 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-2 py-2 text-sm"
            />
            <button
              type="submit"
              className="flex-1 rounded-xl bg-emerald-600 text-white text-sm font-semibold px-3"
            >
              Add
            </button>
          </div>
        </form>
      )}

      {/* Search & Filter + Tabs */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5 bg-slate-100 dark:bg-slate-900 p-1 rounded-2xl border border-slate-200 dark:border-slate-800">
          {[
            { id: "kanban", label: t(language, "kanban"), icon: Kanban },
            { id: "gantt", label: t(language, "gantt"), icon: Sparkles },
            { id: "list", label: t(language, "list"), icon: ListFilter },
            { id: "analytics", label: t(language, "analytics"), icon: BarChart3 },
            { id: "docs", label: t(language, "docs"), icon: FileText },
            { id: "workflows", label: t(language, "workflows"), icon: Workflow },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id as WorkspaceTab)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                tab === id
                  ? "bg-white dark:bg-slate-800 text-brand-600 dark:text-white shadow-sm"
                  : "text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
              }`}
            >
              <Icon className="w-3.5 h-3.5" />
              <span>{label}</span>
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder={t(language, "searchPlaceholder")}
              className="pl-8 pr-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs w-56"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-xs"
          >
            <option value="">{t(language, "allStatuses")}</option>
            <option value="backlog">Backlog</option>
            <option value="todo">To Do</option>
            <option value="in_progress">In Progress</option>
            <option value="review">Review</option>
            <option value="done">Done</option>
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 px-2.5 py-1.5 text-xs"
          >
            <option value="">{t(language, "allPriorities")}</option>
            <option value="urgent">Urgent</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
      </div>

      {/* Tab Views */}
      {tab === "kanban" && (
        <KanbanBoard
          tasks={tasks}
          language={language}
          onMoveTask={(taskId, status, position) =>
            dispatch(moveTask({ taskId, status, position }))
          }
          onSelectTask={setSelectedTask}
          onQuickAdd={(status) => {
            setNewStatus(status);
            setShowAddTask(true);
          }}
        />
      )}

      {tab === "gantt" && <GanttTimeline tasks={tasks} onSelectTask={setSelectedTask} />}

      {tab === "list" && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/60 text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-3">Task</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Priority</th>
                <th className="px-4 py-3">Points</th>
                <th className="px-4 py-3">Due</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {tasks.map((task) => (
                <tr
                  key={task.id}
                  onClick={() => setSelectedTask(task)}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/40 cursor-pointer"
                >
                  <td className="px-4 py-3 font-medium">{task.title}</td>
                  <td className="px-4 py-3 capitalize">{task.status.replace("_", " ")}</td>
                  <td className="px-4 py-3 capitalize">{task.priority}</td>
                  <td className="px-4 py-3">{task.story_points}</td>
                  <td className="px-4 py-3">{task.due_date || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "analytics" && <ChartsPanel analytics={analytics} />}

      {tab === "docs" && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">
              {docs[0]?.title || "Collaborative Project Notes"}
            </h3>
            <button
              type="button"
              onClick={handleSaveDoc}
              className="px-3.5 py-1.5 rounded-xl bg-brand-600 text-white text-xs font-semibold"
            >
              Sync Document
            </button>
          </div>
          <textarea
            rows={12}
            value={docContent}
            onChange={(e) => setDocContent(e.target.value)}
            className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-3 font-mono text-xs"
          />
        </div>
      )}

      {tab === "workflows" && (
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 space-y-4">
          <h3 className="text-sm font-semibold">Custom Workflow Automations</h3>
          <form onSubmit={handleCreateWorkflow} className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <input
              value={wfName}
              onChange={(e) => setWfName(e.target.value)}
              placeholder="Rule name..."
              required
              className="rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-xs"
            />
            <select
              value={wfTrigger}
              onChange={(e) => setWfTrigger(e.target.value as TaskStatus)}
              className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
            >
              <option value="todo">When status → To Do</option>
              <option value="in_progress">When status → In Progress</option>
              <option value="review">When status → Review</option>
              <option value="done">When status → Done</option>
            </select>
            <input
              value={wfValue}
              onChange={(e) => setWfValue(e.target.value)}
              placeholder="Tag to add (e.g. shipped)"
              className="rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="rounded-xl bg-brand-600 text-white text-xs font-semibold px-4 py-2"
            >
              Add Rule
            </button>
          </form>

          <div className="space-y-2">
            {workflows.map((rule) => (
              <div
                key={rule.id}
                className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs"
              >
                <div>
                  <span className="font-semibold">{rule.name}</span>
                  <span className="text-slate-500 ml-2">
                    On <code>{rule.trigger_status}</code> → {rule.action_type} (<code>{rule.action_value}</code>)
                  </span>
                </div>
                <span className="text-emerald-500 font-semibold">Active</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {selectedTask && (
        <TaskModal
          task={selectedTask}
          onClose={() => setSelectedTask(null)}
          onUpdated={(updated) => dispatch(upsertTaskFromSocket(updated))}
          onDeleted={(id) => {
            dispatch(deleteTask(id));
            setSelectedTask(null);
          }}
        />
      )}
    </div>
  );
};

