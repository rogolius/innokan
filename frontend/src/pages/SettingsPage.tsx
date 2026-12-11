import { useEffect, useState, type FormEvent } from "react";
import { Loader2, Plus, Save, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProject } from "@/pages/ProjectPage";
import type { Label as LabelType } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";

const LABEL_COLORS = ["#64748b", "#ef4444", "#f59e0b", "#22c55e", "#3b82f6", "#8b5cf6", "#ec4899"];
const NONE = "none";

export function SettingsPage() {
  const { project, reloadProject } = useProject();
  const { user } = useAuth();
  const [labels, setLabels] = useState<LabelType[]>([]);
  const [wip, setWip] = useState({
    wip_todo: project.wip_todo?.toString() ?? "",
    wip_in_progress: project.wip_in_progress?.toString() ?? "",
    wip_review: project.wip_review?.toString() ?? "",
  });
  const [labelForm, setLabelForm] = useState({ name: "", color: LABEL_COLORS[0] });
  const [saving, setSaving] = useState(false);

  const canManage = user?.role === "admin" || user?.role === "scrum_master";

  const loadLabels = () => {
    api
      .get<LabelType[]>(`/projects/${project.id}/labels`)
      .then(setLabels)
      .catch((e) => toast.error(e.message));
  };

  useEffect(loadLabels, [project.id]);

  const saveWip = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put(`/projects/${project.id}`, {
        wip_todo: wip.wip_todo === "" ? null : Number(wip.wip_todo),
        wip_in_progress: wip.wip_in_progress === "" ? null : Number(wip.wip_in_progress),
        wip_review: wip.wip_review === "" ? null : Number(wip.wip_review),
      });
      toast.success("Limitări WIP salvate");
      reloadProject();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    } finally {
      setSaving(false);
    }
  };

  const addLabel = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.post(`/projects/${project.id}/labels`, labelForm);
      setLabelForm({ name: "", color: LABEL_COLORS[0] });
      loadLabels();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const deleteLabel = async (label: LabelType) => {
    try {
      await api.del(`/projects/${project.id}/labels/${label.id}`);
      loadLabels();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const wipField = (
    id: "wip_todo" | "wip_in_progress" | "wip_review",
    title: string
  ) => (
    <div className="space-y-2">
      <Label htmlFor={id}>{title}</Label>
      <Select
        value={wip[id] || NONE}
        onValueChange={(v) => setWip({ ...wip, [id]: v === NONE ? "" : v })}
      >
        <SelectTrigger id={id}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value={NONE}>Fără limită</SelectItem>
          {[2, 3, 4, 5, 6, 8, 10].map((n) => (
            <SelectItem key={n} value={String(n)}>
              {n} taskuri
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Limitări WIP</CardTitle>
          <CardDescription>
            Limitează câte taskuri pot fi simultan pe o coloană (Kanban).
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={saveWip} className="space-y-4">
            {wipField("wip_todo", "Coloana „De făcut”")}
            {wipField("wip_in_progress", "Coloana „În lucru”")}
            {wipField("wip_review", "Coloana „Revizuire”")}
            {canManage && (
              <Button type="submit" disabled={saving}>
                {saving ? <Loader2 className="animate-spin" /> : <Save />} Salvează
              </Button>
            )}
          </form>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Etichete</CardTitle>
          <CardDescription>Etichete pentru clasificarea taskurilor.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            {labels.map((l) => (
              <div key={l.id} className="flex items-center gap-2">
                <span
                  className="rounded-full px-2.5 py-0.5 text-xs font-medium text-white"
                  style={{ backgroundColor: l.color }}
                >
                  {l.name}
                </span>
                {canManage && (
                  <Button
                    size="icon"
                    variant="ghost"
                    className="ml-auto h-7 w-7"
                    onClick={() => deleteLabel(l)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-destructive" />
                  </Button>
                )}
              </div>
            ))}
            {labels.length === 0 && (
              <p className="text-sm text-muted-foreground">Nicio etichetă definită.</p>
            )}
          </div>
          {canManage && (
            <form onSubmit={addLabel} className="flex items-end gap-2">
              <div className="flex-1 space-y-2">
                <Label htmlFor="lname">Nume etichetă</Label>
                <Input
                  id="lname"
                  value={labelForm.name}
                  onChange={(e) => setLabelForm({ ...labelForm, name: e.target.value })}
                  required
                  placeholder="bug, feature…"
                />
              </div>
              <div className="space-y-2">
                <Label>Culoare</Label>
                <div className="flex gap-1">
                  {LABEL_COLORS.map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setLabelForm({ ...labelForm, color: c })}
                      className={`h-6 w-6 rounded-full ${
                        labelForm.color === c ? "ring-2 ring-ring ring-offset-1" : ""
                      }`}
                      style={{ backgroundColor: c }}
                    />
                  ))}
                </div>
              </div>
              <Button type="submit">
                <Plus /> Adaugă
              </Button>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
