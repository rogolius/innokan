import { useEffect, useState, type FormEvent } from "react";
import { Flag, Loader2, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProject } from "@/pages/ProjectPage";
import type { Epic } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader,
  DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Textarea } from "@/components/ui/textarea";

const COLORS = ["#8b5cf6", "#3b82f6", "#22c55e", "#f59e0b", "#ef4444", "#ec4899", "#14b8a6"];

export function EpicsPage() {
  const { project } = useProject();
  const { user } = useAuth();
  const [epics, setEpics] = useState<Epic[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: "", color: COLORS[0], description: "" });

  const canDelete = user?.role === "admin" || user?.role === "scrum_master";

  const load = () => {
    api
      .get<Epic[]>(`/projects/${project.id}/epics`)
      .then(setEpics)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, [project.id]);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/projects/${project.id}/epics`, form);
      toast.success("Epic creat");
      setOpen(false);
      setForm({ name: "", color: COLORS[0], description: "" });
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    } finally {
      setBusy(false);
    }
  };

  const onDelete = async (epic: Epic) => {
    if (!confirm(`Ștergi epicul „${epic.name}”?`)) return;
    try {
      await api.del(`/projects/${project.id}/epics/${epic.id}`);
      toast.success("Epic șters");
      load();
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
        <h2 className="text-lg font-semibold">Epice</h2>
        <Dialog open={open} onOpenChange={setOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus /> Epic nou
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Epic nou</DialogTitle>
              <DialogDescription>
                Un epic grupează taskuri mari pe aceeași direcție de produs.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={onCreate} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="ename">Nume</Label>
                <Input
                  id="ename"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                  placeholder="Autentificare"
                />
              </div>
              <div className="space-y-2">
                <Label>Culoare</Label>
                <div className="flex gap-2">
                  {COLORS.map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setForm({ ...form, color: c })}
                      className={`h-7 w-7 rounded-full transition-transform ${
                        form.color === c ? "scale-110 ring-2 ring-ring ring-offset-2" : ""
                      }`}
                      style={{ backgroundColor: c }}
                    />
                  ))}
                </div>
              </div>
              <div className="space-y-2">
                <Label htmlFor="edesc">Descriere (opțional)</Label>
                <Textarea
                  id="edesc"
                  value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
              <DialogFooter>
                <Button type="submit" disabled={busy}>
                  {busy && <Loader2 className="animate-spin" />} Creează
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>

      {epics.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-16 text-center text-muted-foreground">
            <Flag className="h-10 w-10" />
            <p>Niciun epic încă.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {epics.map((ep) => {
            const pct = ep.task_count > 0 ? Math.round((ep.completed_count / ep.task_count) * 100) : 0;
            return (
              <Card key={ep.id} className="relative">
                <div className="h-2 rounded-t-lg" style={{ backgroundColor: ep.color }} />
                <CardContent className="space-y-3 p-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold">{ep.name}</h3>
                      {ep.description && (
                        <p className="text-sm text-muted-foreground">{ep.description}</p>
                      )}
                    </div>
                    {canDelete && (
                      <Button
                        size="icon"
                        variant="ghost"
                        className="h-7 w-7"
                        onClick={() => onDelete(ep)}
                      >
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    )}
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="secondary">
                      {ep.completed_count}/{ep.task_count} taskuri
                    </Badge>
                    <Badge variant="outline">{pct}%</Badge>
                  </div>
                  <Progress value={pct} className="h-2" />
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
