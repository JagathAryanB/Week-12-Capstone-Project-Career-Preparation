import React, { useEffect, useState } from "react";
import { Paperclip, Send, Trash2, Upload, X } from "lucide-react";
import {
  apiRequest,
  TaskAttachment,
  TaskComment,
  TaskItem,
  TaskPriority,
  TaskStatus,
} from "../services/api";

interface TaskModalProps {
  task: TaskItem;
  onClose: () => void;
  onUpdated: (task: TaskItem) => void;
  onDeleted: (taskId: number) => void;
}

export const TaskModal: React.FC<TaskModalProps> = ({
  task,
  onClose,
  onUpdated,
  onDeleted,
}) => {
  const [title, setTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description);
  const [status, setStatus] = useState<TaskStatus>(task.status);
  const [priority, setPriority] = useState<TaskPriority>(task.priority);
  const [comments, setComments] = useState<TaskComment[]>([]);
  const [attachments, setAttachments] = useState<TaskAttachment[]>([]);
  const [commentBody, setCommentBody] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiRequest<TaskComment[]>(`/api/v1/tasks/${task.id}/comments`).then(setComments).catch(() => {});
    apiRequest<TaskAttachment[]>(`/api/v1/tasks/${task.id}/attachments`).then(setAttachments).catch(() => {});
  }, [task.id]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (title.trim().length < 2) return;
    setSaving(true);
    try {
      const updated = await apiRequest<TaskItem>(`/api/v1/tasks/${task.id}`, {
        method: "PATCH",
        body: JSON.stringify({ title, description, status, priority }),
      });
      onUpdated(updated);
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!commentBody.trim()) return;
    const created = await apiRequest<TaskComment>(`/api/v1/tasks/${task.id}/comments`, {
      method: "POST",
      body: JSON.stringify({ body: commentBody }),
    });
    setComments((prev) => [...prev, created]);
    setCommentBody("");
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    const uploaded = await apiRequest<TaskAttachment>(`/api/v1/tasks/${task.id}/attachments`, {
      method: "POST",
      body: form,
    });
    setAttachments((prev) => [uploaded, ...prev]);
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Task details"
      className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
    >
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-4">
          <span className="text-xs font-semibold text-brand-600 dark:text-brand-500">
            TASK #{task.id}
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => onDeleted(task.id)}
              aria-label="Delete task"
              className="p-1.5 rounded-lg text-rose-500 hover:bg-rose-500/10"
            >
              <Trash2 className="w-4 h-4" />
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close modal"
              className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <form onSubmit={handleSave} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Title</label>
            <input
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={2}
              className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value as TaskStatus)}
                className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                <option value="backlog">Backlog</option>
                <option value="todo">To Do</option>
                <option value="in_progress">In Progress</option>
                <option value="review">Review</option>
                <option value="done">Done</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value as TaskPriority)}
                className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Description (supports @mentions)</label>
            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
            />
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-2 rounded-xl bg-brand-600 text-white text-sm font-medium hover:bg-brand-700 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save Changes"}
            </button>
          </div>
        </form>

        {/* Attachments */}
        <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between mb-2">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Attachments ({attachments.length})
            </h4>
            <label className="inline-flex items-center gap-1.5 text-xs font-medium text-brand-600 cursor-pointer hover:underline">
              <Upload className="w-3.5 h-3.5" />
              <span>Upload File</span>
              <input type="file" onChange={handleUpload} className="hidden" />
            </label>
          </div>
          <div className="space-y-1.5">
            {attachments.map((att) => (
              <div
                key={att.id}
                className="flex items-center justify-between text-xs px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800/60"
              >
                <span className="flex items-center gap-2 truncate">
                  <Paperclip className="w-3.5 h-3.5 text-slate-400" />
                  {att.original_filename}
                </span>
                <span className="text-slate-400">{Math.ceil(att.size_bytes / 1024)} KB</span>
              </div>
            ))}
          </div>
        </div>

        {/* Comments */}
        <div className="mt-6 pt-5 border-t border-slate-200 dark:border-slate-800">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">
            Comments & @mentions ({comments.length})
          </h4>
          <div className="space-y-2.5 max-h-44 overflow-y-auto mb-3">
            {comments.map((c) => (
              <div key={c.id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 text-xs">
                <span className="font-semibold">@{c.author_username}</span>
                <p className="mt-1 text-slate-700 dark:text-slate-300">{c.body}</p>
              </div>
            ))}
          </div>
          <form onSubmit={handleAddComment} className="flex gap-2">
            <input
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              placeholder="Write a comment... tag @demo or @alex"
              className="flex-1 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="px-3 py-2 rounded-xl bg-brand-600 text-white text-xs font-medium inline-flex items-center gap-1"
            >
              <Send className="w-3.5 h-3.5" />
              Post
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

