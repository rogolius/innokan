import { useEffect, useState, type FormEvent } from "react";
import { CalendarDays, Loader2, Play, Plus, Target, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProject } from "@/pages/ProjectPage";
import type { Sprint } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader,
  DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";

const STATUS_BADGE: Record<Sprint["status"], { label: string; variant: "default" | "secondary" | "outline" }> = {
  planning: { label: "Planificat", variant: "outline" },
  active: { label: "Activ", variant: "default" },
  completed: { label: "Încheiat", variant: "secondary" },
};

export function SprintsPage() {
  const { project, reloadProject } = useProject();
  const { user } = useAuth();
  const [sprints, setSprints] = useState<Sprint[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: "", goal: "", start_date: "", end_date: "" });

  const canManage = user?.role === "admin" || user?.role === "scrum_master";

  const load = () => {
    api
      .get<Sprint[]>(`/projects/${project.id}/sprints`)
      .then(setSprints)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, [project.id]);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/projects/${project.id}/sprints`, {
        name: form.name,
        goal: form.goal,
        start_date: form.start_date || null,
        end_date: form.end_date || null,
      });
      toast.success("Sprint creat");
      setOpen(false);
      setForm({ name: "", goal: "", start_date: "", end_date: "" });
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    } finally {
      setBusy(false);
    }
  };

  const act = async (sprintId: number, action: "start" | "complete") => {
    try {
      await api.post(`/projects/${project.id}/sprints/${sprintId}/${action}`);
      toast.success(action === "start" ? "Sprint pornit" : "Sprint încheiat");
      load();
      reloadProject();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const onDelete = async (sprint: Sprint) => {
    if (!confirm(`Ștergi sprintul „${sprint.name}”? Taskurile vor rămâne în board.`)) return;
    try {
      await api.del(`/projects/${project.id}/sprints/${sprint.id}`);
      toast.success("Sprint șters");
      load();
      reloadProject();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  if (loading) {
    return (
      <div className="flex h-40 items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 animate-spin" /> Se încarcă…
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Sprinturi</h2>
        {canManage && (
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus /> Sprint nou
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Sprint nou</DialogTitle>
                <DialogDescription>
                  Setează obiectivul și intervalul a două săptămâni (sau altă durată).
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={onCreate} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="sname">Nume</Label>
                  <Input
                    id="sname"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    required
                    placeholder="Sprint 1"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="sgoal">Obiectiv</Label>
                  <Textarea
                    id="sgoal"
                    value={form.goal}
                    onChange={(e) => setForm({ ...form, goal: e.target.value })}
                    placeholder="Ce vrem să livrăm în acest sprint?"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="sstart">Începe</Label>
                    <Input
                      id="sstart"
                      type="date"
                      value={form.start_date}
                      onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="send">Se încheie</Label>
                    <Input
                      id="send"
                      type="date"
                      value={form.end_date}
                      onChange={(e) => setForm({ ...form, end_date: e.target.value })}
                    />
                  </div>
                </div>
                <DialogFooter>
                  <Button type="submit" disabled={busy}>
                    {busy && <Loader2 className="animate-spin" />} Creează
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        )}
      </div>

      {sprints.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-16 text-center text-muted-foreground">
            <CalendarDays className="h-10 w-10" />
            <p>Niciun sprint încă.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {sprints.map((s) => {
            const pct = s.total_points > 0 ? Math.round((s.completed_points / s.total_points) * 100) : 0;
            return (
              <Card key={s.id} className={s.status === "active" ? "border-primary" : ""}>
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between">
                    <CardTitle className="flex items-center gap-2 text-base">
                      {s.name}
                      <Badge variant={STATUS_BADGE[s.status].variant}>
                        {STATUS_BADGE[s.status].label}
                      </Badge>
                    </CardTitle>
                    {canManage && s.status !== "completed" && (
                      <div className="flex gap-1">
                        {s.status === "planning" && (
                          <Button size="sm" onClick={() => act(s.id, "start")}>
                            <Play /> Pornește
                          </Button>
                        )}
                        {s.status === "active" && (
                          <Button size="sm" variant="secondary" onClick={() => act(s.id, "complete")}>
                            Încheie
                          </Button>
                        )}
                        <Button
                          size="icon"
                          variant="ghost"
                          className="h-8 w-8"
                          onClick={() => onDelete(s)}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </div>
                    )}
                  </div>
                  {s.goal && <p className="text-sm text-muted-foreground">{s.goal}</p>}
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center gap-4 text-sm text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <CalendarDays className="h-3.5 w-3.5" />
                      {formatDate(s.start_date)} → {formatDate(s.end_date)}
                    </span>
                    <span className="flex items-center gap-1">
                      <Target className="h-3.5 w-3.5" /> {s.task_count} taskuri
                    </span>
                  </div>
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs text-muted-foreground">
                      <span>Progres</span>
                      <span>
                        {s.completed_points}/{s.total_points}p ({pct}%)
                      </span>
                    </div>
                    <Progress value={pct} />
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
