import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { FolderPlus, Kanban, Loader2, Plus, Target, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Project } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

export function ProjectsPage() {
  const { user } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ name: "", key: "", description: "" });

  const canManage = user?.role === "admin" || user?.role === "scrum_master";
  const canDelete = user?.role === "admin";

  const load = () => {
    api
      .get<Project[]>("/projects")
      .then(setProjects)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  const onCreate = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post("/projects", form);
      toast.success("Proiect creat");
      setOpen(false);
      setForm({ name: "", key: "", description: "" });
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    } finally {
      setBusy(false);
    }
  };

  const onDelete = async (project: Project) => {
    if (!confirm(`Ștergi proiectul „${project.name}” și toate taskurile lui?`)) return;
    try {
      await api.del(`/projects/${project.id}`);
      toast.success("Proiect șters");
      load();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center text-muted-foreground">
        <Loader2 className="mr-2 animate-spin" /> Se încarcă…
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Proiecte</h1>
          <p className="text-sm text-muted-foreground">
            Alege un proiect sau creează unul nou pentru echipa ta
          </p>
        </div>
        {canManage && (
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button>
                <Plus /> Proiect nou
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Proiect nou</DialogTitle>
                <DialogDescription>
                  Cheia scurtă (ex. WEB) se folosește în identificatorii taskurilor.
                </DialogDescription>
              </DialogHeader>
              <form onSubmit={onCreate} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="pname">Nume</Label>
                  <Input
                    id="pname"
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    required
                    placeholder="Site corporate"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="pkey">Cheie</Label>
                  <Input
                    id="pkey"
                    value={form.key}
                    onChange={(e) => setForm({ ...form, key: e.target.value.toUpperCase() })}
                    required
                    maxLength={8}
                    placeholder="WEB"
                    className="uppercase"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="pdesc">Descriere (opțional)</Label>
                  <Textarea
                    id="pdesc"
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    placeholder="Ce urmărește proiectul?"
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
        )}
      </div>

      {projects.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center gap-2 py-16 text-center text-muted-foreground">
            <FolderPlus className="h-10 w-10" />
            <p>Niciun proiect încă.</p>
            {canManage && <p className="text-sm">Creează primul proiect apăsând „Proiect nou”.</p>}
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {projects.map((p) => (
            <Card key={p.id} className="group relative transition-shadow hover:shadow-md">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <CardTitle className="text-lg">
                    <Link to={`/projects/${p.id}`} className="hover:underline">
                      {p.name}
                    </Link>
                  </CardTitle>
                  {canDelete && (
                    <Button
                      variant="ghost"
                      size="icon"
                      className="opacity-0 transition-opacity group-hover:opacity-100"
                      onClick={() => onDelete(p)}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  )}
                </div>
                <CardDescription>{p.description || "—"}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="secondary">{p.key}</Badge>
                  <span className="flex items-center gap-1 text-sm text-muted-foreground">
                    <Kanban className="h-3.5 w-3.5" /> {p.task_count} taskuri
                  </span>
                </div>
                {p.active_sprint ? (
                  <div className="rounded-md border bg-muted/40 p-2 text-sm">
                    <div className="flex items-center gap-1.5 font-medium">
                      <Target className="h-3.5 w-3.5" /> {p.active_sprint.name}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {p.active_sprint.completed_points}/{p.active_sprint.total_points} puncte
                      · {p.active_sprint.task_count} taskuri
                    </div>
                  </div>
                ) : (
                  <div className="text-xs text-muted-foreground">Niciun sprint activ</div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
