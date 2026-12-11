import { createContext, useContext, useEffect, useState } from "react";
import { NavLink, Route, Routes, useParams } from "react-router-dom";
import { ArrowLeft, CalendarDays, Flag, LayoutDashboard, Settings, Zap } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import type { Project } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { BoardPage } from "@/pages/BoardPage";
import { SprintsPage } from "@/pages/SprintsPage";
import { EpicsPage } from "@/pages/EpicsPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";

interface ProjectContextValue {
  project: Project;
  reloadProject: () => void;
}

const ProjectContext = createContext<ProjectContextValue | null>(null);

export function useProject(): ProjectContextValue {
  const ctx = useContext(ProjectContext);
  if (!ctx) throw new Error("useProject trebuie folosit în ProjectPage");
  return ctx;
}

const TABS = [
  { to: "", label: "Board", icon: LayoutDashboard, end: true },
  { to: "sprints", label: "Sprinturi", icon: CalendarDays, end: false },
  { to: "epics", label: "Epice", icon: Flag, end: false },
  { to: "reports", label: "Rapoarte", icon: Zap, end: false },
  { to: "settings", label: "Setări", icon: Settings, end: false },
];

export function ProjectPage() {
  const { projectId } = useParams();
  const [project, setProject] = useState<Project | null>(null);

  const load = () => {
    if (!projectId) return;
    api
      .get<Project>(`/projects/${projectId}`)
      .then(setProject)
      .catch((e) => toast.error(e.message));
  };

  useEffect(load, [projectId]);

  if (!project) {
    return <div className="py-16 text-center text-muted-foreground">Se încarcă…</div>;
  }

  return (
    <ProjectContext.Provider value={{ project, reloadProject: load }}>
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <NavLink to="/" className="text-muted-foreground hover:text-foreground">
            <ArrowLeft className="h-5 w-5" />
          </NavLink>
          <div>
            <h1 className="flex items-center gap-2 text-xl font-bold">
              {project.name}
              <Badge variant="secondary">{project.key}</Badge>
            </h1>
            {project.description && (
              <p className="text-sm text-muted-foreground">{project.description}</p>
            )}
          </div>
        </div>
        <nav className="flex gap-1 border-b">
          {TABS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm transition-colors ${
                  isActive
                    ? "border-primary font-medium text-primary"
                    : "border-transparent text-muted-foreground hover:text-foreground"
                }`
              }
            >
              <Icon className="h-4 w-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <Routes>
          <Route index element={<BoardPage />} />
          <Route path="sprints" element={<SprintsPage />} />
          <Route path="epics" element={<EpicsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Routes>
      </div>
    </ProjectContext.Provider>
  );
}
