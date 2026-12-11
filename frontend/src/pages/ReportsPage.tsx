import { useEffect, useMemo, useState } from "react";
import {
  Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { Loader2 } from "lucide-react";

import { api } from "@/lib/api";
import { useProject } from "@/pages/ProjectPage";
import type { Burndown, Sprint, Summary, VelocityEntry } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";

export function ReportsPage() {
  const { project } = useProject();
  const [sprints, setSprints] = useState<Sprint[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [burndown, setBurndown] = useState<Burndown | null>(null);
  const [velocity, setVelocity] = useState<VelocityEntry[]>([]);
  const [selectedSprint, setSelectedSprint] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const loadable = useMemo(() => sprints.filter((s) => s.start_date && s.end_date), [sprints]);

  useEffect(() => {
    Promise.all([
      api.get<Sprint[]>(`/projects/${project.id}/sprints`),
      api.get<Summary>(`/projects/${project.id}/reports/summary`),
      api.get<{ velocity: VelocityEntry[] }>(`/projects/${project.id}/reports/velocity`),
    ])
      .then(([s, sum, vel]) => {
        setSprints(s);
        setSummary(sum);
        setVelocity(vel.velocity);
        const preferred =
          s.find((x) => x.status === "active") ?? s.find((x) => x.status === "planning") ?? s[0];
        if (preferred) setSelectedSprint(String(preferred.id));
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [project.id]);

  useEffect(() => {
    if (!selectedSprint) return;
    api
      .get<Burndown>(`/projects/${project.id}/reports/burndown?sprint_id=${selectedSprint}`)
      .then(setBurndown)
      .catch(() => setBurndown(null));
  }, [selectedSprint, project.id]);

  if (loading) {
    return (
      <div className="flex h-40 items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 animate-spin" /> Se încarcă…
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Total taskuri</p>
            <p className="text-2xl font-bold">{summary?.total_tasks ?? 0}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Total story points</p>
            <p className="text-2xl font-bold">{summary?.total_points ?? 0}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-sm text-muted-foreground">Sprint activ</p>
            {summary?.active_sprint ? (
              <p className="text-2xl font-bold">
                {summary.active_sprint.completed_points}/{summary.active_sprint.total_points}p
              </p>
            ) : (
              <p className="text-2xl font-bold text-muted-foreground">–</p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0">
          <CardTitle className="text-base">Burndown chart</CardTitle>
          <Select value={selectedSprint} onValueChange={setSelectedSprint}>
            <SelectTrigger className="w-56">
              <SelectValue placeholder="Alege sprint" />
            </SelectTrigger>
            <SelectContent>
              {loadable.map((s) => (
                <SelectItem key={s.id} value={String(s.id)}>
                  {s.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </CardHeader>
        <CardContent className="h-72">
          {burndown && burndown.days.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={burndown.days} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend />
                <ReferenceLine
                  y={0}
                  stroke="hsl(142 71% 45%)"
                  strokeDasharray="4 4"
                  label={{ value: "Țintă: 0p", position: "insideTopRight", fontSize: 11 }}
                />
                <Line
                  type="monotone"
                  dataKey="ideal"
                  name="Ideal"
                  stroke="#94a3b8"
                  strokeDasharray="6 6"
                  dot={false}
                />
                <Line
                  type="monotone"
                  dataKey="actual"
                  name="Real"
                  stroke="#8b5cf6"
                  strokeWidth={2}
                  connectNulls={false}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              Selectează un sprint cu date de început și sfârșit.
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Velocity (puncte finalizate per sprint)</CardTitle>
        </CardHeader>
        <CardContent className="h-72">
          {velocity.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={velocity} margin={{ top: 5, right: 20, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="sprint" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Legend />
                <Bar dataKey="committed" name="Angajate" fill="#94a3b8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="completed" name="Finalizate" fill="#8b5cf6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
              Încheie un sprint pentru a vedea velocity-ul.
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
