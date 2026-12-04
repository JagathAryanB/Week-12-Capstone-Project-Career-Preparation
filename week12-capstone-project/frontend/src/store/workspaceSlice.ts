import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import { apiRequest, Project, TaskItem, TaskStatus } from "../services/api";

interface WorkspaceState {
  projects: Project[];
  tasks: TaskItem[];
  loading: boolean;
}

const initialState: WorkspaceState = {
  projects: [],
  tasks: [],
  loading: false,
};

export const fetchProjects = createAsyncThunk("workspace/fetchProjects", async () => {
  return await apiRequest<Project[]>("/api/v1/projects");
});

export const createProject = createAsyncThunk(
  "workspace/createProject",
  async (payload: {
    name: string;
    key: string;
    description: string;
    start_date?: string;
    target_date?: string;
  }) => {
    return await apiRequest<Project>("/api/v1/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }
);

export const fetchTasks = createAsyncThunk(
  "workspace/fetchTasks",
  async (params: { projectId: number; search?: string; status?: string; priority?: string }) => {
    const qs = new URLSearchParams({ project_id: String(params.projectId) });
    if (params.search) qs.set("search", params.search);
    if (params.status) qs.set("status", params.status);
    if (params.priority) qs.set("priority", params.priority);
    return await apiRequest<TaskItem[]>(`/api/v1/tasks?${qs.toString()}`);
  }
);

export const createTask = createAsyncThunk(
  "workspace/createTask",
  async (payload: {
    project_id: number;
    title: string;
    description: string;
    status: TaskStatus;
    priority: string;
    story_points: number;
    start_date?: string | null;
    due_date?: string | null;
    tags?: string[];
  }) => {
    return await apiRequest<TaskItem>("/api/v1/tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }
);

export const moveTask = createAsyncThunk(
  "workspace/moveTask",
  async (payload: { taskId: number; status: TaskStatus; position: number }) => {
    return await apiRequest<TaskItem>(`/api/v1/tasks/${payload.taskId}/move`, {
      method: "POST",
      body: JSON.stringify({ status: payload.status, position: payload.position }),
    });
  }
);

export const deleteTask = createAsyncThunk("workspace/deleteTask", async (taskId: number) => {
  await apiRequest<void>(`/api/v1/tasks/${taskId}`, { method: "DELETE" });
  return taskId;
});

const workspaceSlice = createSlice({
  name: "workspace",
  initialState,
  reducers: {
    upsertTaskFromSocket(state, action: { payload: TaskItem }) {
      const idx = state.tasks.findIndex((t) => t.id === action.payload.id);
      if (idx >= 0) {
        state.tasks[idx] = action.payload;
      } else {
        state.tasks.push(action.payload);
      }
    },
    removeTaskFromSocket(state, action: { payload: number }) {
      state.tasks = state.tasks.filter((t) => t.id !== action.payload);
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchProjects.pending, (state) => {
        state.loading = true;
      })
      .addCase(fetchProjects.fulfilled, (state, action) => {
        state.loading = false;
        state.projects = action.payload;
      })
      .addCase(createProject.fulfilled, (state, action) => {
        state.projects.unshift(action.payload);
      })
      .addCase(fetchTasks.fulfilled, (state, action) => {
        state.tasks = action.payload;
      })
      .addCase(createTask.fulfilled, (state, action) => {
        if (!state.tasks.some((t) => t.id === action.payload.id)) {
          state.tasks.push(action.payload);
        }
      })
      .addCase(moveTask.fulfilled, (state, action) => {
        const idx = state.tasks.findIndex((t) => t.id === action.payload.id);
        if (idx >= 0) state.tasks[idx] = action.payload;
      })
      .addCase(deleteTask.fulfilled, (state, action) => {
        state.tasks = state.tasks.filter((t) => t.id !== action.payload);
      });
  },
});

export const { upsertTaskFromSocket, removeTaskFromSocket } = workspaceSlice.actions;
export default workspaceSlice.reducer;

