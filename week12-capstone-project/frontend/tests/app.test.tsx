import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter } from "react-router-dom";
import { store } from "../src/store";
import App from "../src/App";
import { KanbanBoard } from "../src/components/KanbanBoard";
import { GanttTimeline } from "../src/components/GanttTimeline";
import { t } from "../src/services/i18n";
import { TaskItem } from "../src/services/api";

describe("TaskFlow Pro Frontend", () => {
  it("renders LoginPage when unauthenticated", () => {
    localStorage.removeItem("taskflow_access_token");
    render(
      <Provider store={store}>
        <MemoryRouter>
          <App />
        </MemoryRouter>
      </Provider>
    );
    expect(screen.getByText("TaskFlow Pro")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: "Sign In" })).toHaveLength(2);
    expect(screen.getByRole("button", { name: "OAuth: GitHub" })).toBeInTheDocument();
  });

  it("renders KanbanBoard and GanttTimeline for dated tasks", () => {
    const sampleTasks: TaskItem[] = [
      {
        id: 1,
        project_id: 1,
        title: "Setup FastAPI WebSockets",
        description: "Live updates",
        status: "in_progress",
        priority: "high",
        position: 0,
        story_points: 5,
        start_date: "2026-12-01",
        due_date: "2026-12-10",
        tags: ["backend"],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ];
    render(
      <>
        <KanbanBoard
          tasks={sampleTasks}
          language="en"
          onMoveTask={vi.fn()}
          onSelectTask={vi.fn()}
          onQuickAdd={vi.fn()}
        />
        <GanttTimeline tasks={sampleTasks} onSelectTask={vi.fn()} />
      </>
    );
    expect(screen.getAllByText("Setup FastAPI WebSockets").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("#backend")).toBeInTheDocument();
    expect(screen.getByText("In Progress")).toBeInTheDocument();
    expect(screen.getByText("Project Gantt Timeline")).toBeInTheDocument();
  });

  it("translates UI keys across EN, ES, and FR", () => {
    expect(t("en", "kanban")).toBe("Kanban Board");
    expect(t("es", "kanban")).toBe("Tablero Kanban");
    expect(t("fr", "kanban")).toBe("Tableau Kanban");
  });
});
