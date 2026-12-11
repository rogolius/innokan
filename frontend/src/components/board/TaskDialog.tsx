import { useEffect, useState, type FormEvent } from "react";
import { Loader2, Plus, Trash2, X } from "lucide-react";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type {
  Epic, Label as LabelType, Project, Sprint, Task, TaskDetail, User,
} from "@/lib/types";
import { STATUS_LABELS, STATUS_ORDER } from "@/lib/types";
import { formatDate, formatBytes, formatDateTime, initials } from "@/lib/utils";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select, SelectContent, SelectItem, SelectTrigger, SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Textarea } from "@/components/ui/textarea";

const NONE = "none";

interface TaskDialogProps {
  project: Project;
  task: Task | null;
  defaultStatus: Task["status"];
  onClose: () => void;
  onSaved: () => void;
}

export function TaskDialog({ project, task, defaultStatus, onClose, onSaved }: TaskDialogProps) {
  const { user } = useAuth();
  const [detail, setDetail] = useState<TaskDetail | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [epics, setEpics] = useState<Epic[]>([]);
  const [labels, setLabels] = useState<LabelType[]>([]);
  const [sprints, setSprints] = useState<Sprint[]>([]);
  const [saving, setSaving] = useState(false);

  const [title, setTitle] = useState(task?.title ?? "");
  const [description, setDescription] = useState(task?.description ?? "");
  const [status, setStatus] = useState<Task["status"]>(task?.status ?? defaultStatus);
  const [storyPoints, setStoryPoints] = useState<string>(task?.story_points?.toString() ?? "");
  const [assigneeId, setAssigneeId] = useState<string>(task?.assignee_id?.toString() ?? NONE);
  const [epicId, setEpicId] = useState<string>(task?.epic_id?.toString() ?? NONE);
  const [sprintId, setSprintId] = useState<string>(task?.sprint_id?.toString() ?? NONE);
  const [dueDate, setDueDate] = useState<string>(task?.due_date ?? "");
  const [labelIds, setLabelIds] = useState<number[]>(task?.labels.map((l) => l.id) ?? []);

  const [commentText, setCommentText] = useState("");
  const [checkText, setCheckText] = useState("");

  useEffect(() => {
    api.get<User[]>("/users").then(setUsers).catch(() => {});
    api.get<Epic[]>(`/projects/${project.id}/epics`).then(setEpics).catch(() => {});
    api.get<LabelType[]>(`/projects/${project.id}/labels`).then(setLabels).catch(() => {});
    api.get<Sprint[]>(`/projects/${project.id}/sprints`).then(setSprints).catch(() => {});
  }, [project.id]);

  const loadDetail = () => {
    if (!task) return;
    api
      .get<TaskDetail>(`/projects/${project.id}/tasks/${task.id}`)
      .then(setDetail)
      .catch((e) => toast.error(e.message));
  };

  useEffect(loadDetail, [task?.id]);

  const onSave = async (e?: FormEvent) => {
    e?.preventDefault();
    setSaving(true);
    const body = {
      title,
      description,
      status,
      story_points: storyPoints === "" ? null : Number(storyPoints),
      assignee_id: assigneeId === NONE ? null : Number(assigneeId),
      epic_id: epicId === NONE ? null : Number(epicId),
      sprint_id: sprintId === NONE ? null : Number(sprintId),
      due_date: dueDate || null,
      label_ids: labelIds,
    };
    try {
      if (task) {
        await api.put(`/projects/${project.id}/tasks/${task.id}`, body);
      } else {
        await api.post(`/projects/${project.id}/tasks`, body);
      }
      toast.success(task ? "Task actualizat" : "Task creat");
      onSaved();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    } finally {
      setSaving(false);
    }
  };

  const onDelete = async () => {
    if (!task) return;
    if (!confirm("Ștergi acest task?")) return;
    try {
      await api.del(`/projects/${project.id}/tasks/${task.id}`);
      toast.success("Task șters");
      onSaved();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const addComment = async () => {
    if (!task || !commentText.trim()) return;
    try {
      await api.post(`/projects/${project.id}/tasks/${task.id}/comments`, { text: commentText.trim() });
      setCommentText("");
      loadDetail();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const addChecklistItem = async () => {
    if (!task || !checkText.trim()) return;
    try {
      await api.post(`/projects/${project.id}/tasks/${task.id}/checklist`, { text: checkText.trim() });
      setCheckText("");
      loadDetail();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const toggleChecklist = async (itemId: number, done: boolean) => {
    if (!task) return;
    try {
      await api.put(`/projects/${project.id}/tasks/${task.id}/checklist/${itemId}`, { done });
      loadDetail();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Eroare");
    }
  };

  const removeChecklistItem = async (itemId: number) => {
    if (!task) return;
    await api.del(`/projects/${project.id}/tasks/${task.id}/checklist/${itemId}`).catch(() => {});
    loadDetail();
  };

  const uploadFiles = async (files: FileList | null) => {
    if (!task || !files?.length) return;
    for (const f of Array.from(files)) {
      const single = new FormData();
      single.append("file", f);
      try {
        await api.upload(`/projects/${project.id}/tasks/${task.id}/attachments`, single);
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Eroare la upload");
      }
    }
    loadDetail();
  };

  const downloadAttachment = async (id: number, filename: string) => {
    try {
      await api.download(
        `/projects/${project.id}/tasks/attachments/${id}/download`,
        filename
      );
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Eroare la descărcare");
    }
  };

  const removeAttachment = async (id: number) => {
    if (!task) return;
    await api.del(`/projects/${project.id}/tasks/${task.id}/attachments/${id}`).catch(() => {});
    loadDetail();
  };

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[90vh] max-w-3xl overflow-y-auto">
        <DialogHeader>
          <DialogTitle>{task ? `Task #${task.id}` : "Task nou"}</DialogTitle>
        </DialogHeader>

        <form onSubmit={onSave} className="grid gap-6 md:grid-cols-[1fr_220px]">
          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Titlu</Label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} required />
            </div>
            <div className="space-y-2">
              <Label>Descriere</Label>
              <Textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Detalii, pași de reproducere, criterii de acceptare…"
                rows={4}
              />
            </div>

            {task && detail && (
              <>
                <Separator />
                <div className="space-y-2">
                  <h4 className="text-sm font-semibold">
                    Checklist ({detail.checklist_done}/{detail.checklist_total})
                  </h4>
                  {detail.checklist.map((item) => (
                    <div key={item.id} className="flex items-center gap-2">
                      <Checkbox
                        checked={item.done}
                        onCheckedChange={(c) => toggleChecklist(item.id, c === true)}
                      />
                      <span className={item.done ? "flex-1 text-sm text-muted-foreground line-through" : "flex-1 text-sm"}>
                        {item.text}
                      </span>
                      <Button type="button" variant="ghost" size="icon" className="h-6 w-6" onClick={() => removeChecklistItem(item.id)}>
                        <X className="h-3 w-3" />
                      </Button>
                    </div>
                  ))}
                  <div className="flex gap-2">
                    <Input
                      value={checkText}
                      onChange={(e) => setCheckText(e.target.value)}
                      placeholder="Item nou…"
                      className="h-8"
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          e.preventDefault();
                          addChecklistItem();
                        }
                      }}
                    />
                    <Button type="button" variant="outline" size="sm" onClick={addChecklistItem}>
                      <Plus className="h-4 w-4" />
                    </Button>
                  </div>
                </div>

                <Separator />
                <div className="space-y-2">
                  <h4 className="text-sm font-semibold">
                    Atașamente ({detail.attachments.length})
                  </h4>
                  {detail.attachments.map((a) => (
                    <div key={a.id} className="flex items-center gap-2 text-sm">
                      <button
                        type="button"
                        onClick={() => downloadAttachment(a.id, a.filename)}
                        className="flex-1 truncate text-left text-primary hover:underline"
                      >
                        {a.filename}
                      </button>
                      <span className="text-xs text-muted-foreground">{formatBytes(a.size)}</span>
                      <Button type="button" variant="ghost" size="icon" className="h-6 w-6" onClick={() => removeAttachment(a.id)}>
                        <Trash2 className="h-3 w-3" />
                      </Button>
                    </div>
                  ))}
                  <label className="flex cursor-pointer items-center gap-2 text-sm text-muted-foreground hover:text-foreground">
                    <Plus className="h-4 w-4" />
                    Adaugă fișiere
                    <input
                      type="file"
                      multiple
                      className="hidden"
                      onChange={(e) => uploadFiles(e.target.files)}
                    />
                  </label>
                </div>

                <Separator />
                <div className="space-y-3">
                  <h4 className="text-sm font-semibold">Comentarii ({detail.comments.length})</h4>
                  {detail.comments.map((c) => (
                    <div key={c.id} className="flex gap-2">
                      <Avatar className="h-7 w-7">
                        <AvatarFallback
                          className="text-[10px] text-white"
                          style={{ backgroundColor: c.user.avatar_color }}
                        >
                          {initials(c.user.name)}
                        </AvatarFallback>
                      </Avatar>
                      <div className="flex-1 rounded-md bg-muted p-2">
                        <div className="flex items-center gap-2 text-xs">
                          <span className="font-medium">{c.user.name}</span>
                          <span className="text-muted-foreground">{formatDateTime(c.created_at)}</span>
                        </div>
                        <p className="whitespace-pre-wrap text-sm">{c.text}</p>
                      </div>
                    </div>
                  ))}
                  <div className="flex gap-2">
                    <Textarea
                      value={commentText}
                      onChange={(e) => setCommentText(e.target.value)}
                      placeholder="Scrie un comentariu…"
                      rows={2}
                      className="min-h-[60px]"
                    />
                    <Button type="button" onClick={addComment} disabled={!commentText.trim()}>
                      Trimite
                    </Button>
                  </div>
                </div>
              </>
            )}
          </div>

          <div className="space-y-4">
            <div className="space-y-2">
              <Label>Status</Label>
              <Select value={status} onValueChange={(v) => setStatus(v as Task["status"])}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {STATUS_ORDER.map((s) => (
                    <SelectItem key={s} value={s}>
                      {STATUS_LABELS[s]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Story points</Label>
              <Select value={storyPoints || NONE} onValueChange={(v) => setStoryPoints(v === NONE ? "" : v)}>
                <SelectTrigger>
                  <SelectValue placeholder="–" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>Fără puncte</SelectItem>
                  {[1, 2, 3, 5, 8, 13, 21].map((p) => (
                    <SelectItem key={p} value={String(p)}>
                      {p}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Responsabil</Label>
              <Select value={assigneeId} onValueChange={setAssigneeId}>
                <SelectTrigger>
                  <SelectValue placeholder="Nimeni" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>Nimeni</SelectItem>
                  {users.map((u) => (
                    <SelectItem key={u.id} value={String(u.id)}>
                      {u.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Sprint</Label>
              <Select value={sprintId} onValueChange={setSprintId}>
                <SelectTrigger>
                  <SelectValue placeholder="Fără sprint" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>Fără sprint</SelectItem>
                  {sprints
                    .filter((s) => s.status !== "completed")
                    .map((s) => (
                      <SelectItem key={s.id} value={String(s.id)}>
                        {s.name} {s.status === "active" ? "(activ)" : ""}
                      </SelectItem>
                    ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Epic</Label>
              <Select value={epicId} onValueChange={setEpicId}>
                <SelectTrigger>
                  <SelectValue placeholder="Fără epic" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value={NONE}>Fără epic</SelectItem>
                  {epics.map((ep) => (
                    <SelectItem key={ep.id} value={String(ep.id)}>
                      {ep.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label>Data limită</Label>
              <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </div>
            <div className="space-y-2">
              <Label>Etichete</Label>
              <div className="flex flex-wrap gap-1.5">
                {labels.map((l) => {
                  const active = labelIds.includes(l.id);
                  return (
                    <button
                      key={l.id}
                      type="button"
                      onClick={() =>
                        setLabelIds((prev) =>
                          active ? prev.filter((id) => id !== l.id) : [...prev, l.id]
                        )
                      }
                      className={`rounded-full px-2 py-0.5 text-[11px] font-medium text-white transition-opacity ${
                        active ? "opacity-100" : "opacity-40"
                      }`}
                      style={{ backgroundColor: l.color }}
                    >
                      {l.name}
                    </button>
                  );
                })}
                {labels.length === 0 && (
                  <p className="text-xs text-muted-foreground">
                    Nicio etichetă — creează în Setări.
                  </p>
                )}
              </div>
            </div>

            {task && (
              <div className="space-y-1 text-xs text-muted-foreground">
                <p>Creat: {formatDateTime(task.created_at)}</p>
                {task.completed_at && <p>Finalizat: {formatDateTime(task.completed_at)}</p>}
                {task.due_date && <p>Deadline: {formatDate(task.due_date)}</p>}
              </div>
            )}

            <div className="flex gap-2 pt-2">
              <Button type="submit" disabled={saving} className="flex-1">
                {saving && <Loader2 className="animate-spin" />}
                {task ? "Salvează" : "Creează"}
              </Button>
              {task && (
                <Button type="button" variant="destructive" onClick={onDelete}>
                  <Trash2 />
                </Button>
              )}
            </div>
            {task && user?.role === "developer" && (
              <Badge variant="outline" className="w-full justify-center text-[10px]">
                #{task.id} · {project.key}
              </Badge>
            )}
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
