import React, { useEffect, useState } from "react";
import { Calendar, CheckCircle, Plus, Send, Trash2 } from "lucide-react";
import { useDispatch } from "react-redux";
import { apiRequest, downloadProtectedFile, IntegrationItem } from "../services/api";
import { AppDispatch } from "../store";
import { addToast } from "../store/uiSlice";

export const IntegrationsPage: React.FC = () => {
  const dispatch = useDispatch<AppDispatch>();
  const [items, setItems] = useState<IntegrationItem[]>([]);
  const [provider, setProvider] = useState<IntegrationItem["provider"]>("github");
  const [endpointUrl, setEndpointUrl] = useState("");
  const [secretHint, setSecretHint] = useState("");

  useEffect(() => {
    apiRequest<IntegrationItem[]>("/api/v1/integrations?project_id=1")
      .then(setItems)
      .catch(() => {});
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const created = await apiRequest<IntegrationItem>("/api/v1/integrations", {
      method: "POST",
      body: JSON.stringify({
        project_id: 1,
        provider,
        endpoint_url: endpointUrl,
        secret_hint: secretHint,
      }),
    });
    setItems((prev) => [created, ...prev]);
    setEndpointUrl("");
    setSecretHint("");
    dispatch(addToast({ text: `${provider} integration added`, tone: "success" }));
  };

  const handleTest = async (id: number) => {
    await apiRequest(`/api/v1/integrations/${id}/test`, { method: "POST" });
    dispatch(addToast({ text: "Webhook test payload queued via Celery", tone: "info" }));
  };

  const handleDelete = async (id: number) => {
    await apiRequest(`/api/v1/integrations/${id}`, { method: "DELETE" });
    setItems((prev) => prev.filter((i) => i.id !== id));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Integration Ecosystem</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Connect GitHub/GitLab repositories, Slack/Teams alerts, and iCal calendar feeds.
          </p>
        </div>
        <button
          type="button"
          onClick={() =>
            downloadProtectedFile("/api/v1/integrations/projects/1/calendar.ics", "taskflow.ics")
          }
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
        >
          <Calendar className="w-4 h-4 text-brand-500" />
          <span>Download iCal Feed (.ics)</span>
        </button>
      </div>

      <form
        onSubmit={handleAdd}
        className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 grid grid-cols-1 md:grid-cols-4 gap-3"
      >
        <select
          value={provider}
          onChange={(e) => setProvider(e.target.value as IntegrationItem["provider"])}
          className="rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-sm"
        >
          <option value="github">GitHub</option>
          <option value="gitlab">GitLab</option>
          <option value="slack">Slack</option>
          <option value="teams">Microsoft Teams</option>
          <option value="calendar">Calendar Sync</option>
        </select>
        <input
          value={endpointUrl}
          onChange={(e) => setEndpointUrl(e.target.value)}
          placeholder="Webhook URL (https://...)"
          required
          className="md:col-span-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-transparent px-3 py-2 text-sm"
        />
        <button
          type="submit"
          className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-brand-600 text-white text-sm font-semibold px-4 py-2"
        >
          <Plus className="w-4 h-4" />
          <span>Connect</span>
        </button>
      </form>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((item) => (
          <div
            key={item.id}
            className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 flex items-center justify-between gap-3"
          >
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold uppercase px-2 py-0.5 rounded bg-brand-50 dark:bg-brand-900/30 text-brand-600 dark:text-indigo-300">
                  {item.provider}
                </span>
                <span className="inline-flex items-center gap-1 text-xs text-emerald-500">
                  <CheckCircle className="w-3.5 h-3.5" /> Connected
                </span>
              </div>
              <p className="text-xs text-slate-500 truncate mt-2">{item.endpoint_url}</p>
            </div>
            <div className="flex items-center gap-2 shrink-0">
              <button
                type="button"
                onClick={() => handleTest(item.id)}
                className="p-2 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
                title="Send test ping"
              >
                <Send className="w-4 h-4" />
              </button>
              <button
                type="button"
                onClick={() => handleDelete(item.id)}
                className="p-2 rounded-lg text-rose-500 hover:bg-rose-500/10"
                title="Remove integration"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

