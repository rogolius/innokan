import { useEffect, useMemo, useState } from "react";
import {
  DndContext,
  PointerSensor,
  DragOverlay,
  closestCorners,
  useSensor,
  useSensors,
  type DragEndEvent,
  type DragStartEvent,
} from "@dnd-kit/core";
import { arrayMove } from "@dnd-kit/sortable";
import { toast } from "sonner";

import { api } from "@/lib/api";
import { useProject } from "@/pages/ProjectPage";
import type { Task, TaskStatus } from "@/lib/types";
import { STATUS_LABELS, STATUS_ORDER } from "@/lib/types";
import { Column } from "@/components/board/Column";
import { TaskCard } from "@/components/board/TaskCard";
import { TaskDialog } from "@/components/board/TaskDialog";

export function BoardPage() {
  const { project, reloadProject } = useProject();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [activeTask, setActiveTask] = useState<Task | null>(null);
  const [editing, setEditing] = useState<{ task: Task | null; status: TaskStatus } | null>(null);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 5 } }));

  const load = () => {
    api
      .get<Task[]>(`/projects/${project.id}/tasks`)
      .then((data) => setTasks(data.sort((a, b) => a.position - b.position)))
      .catch((e) => toast.error(e.message));
  };

  useEffect(load, [project.id]);

  const byStatus = useMemo(() => {
    const map: Record<TaskStatus, Task[]> = {
      backlog: [],
      todo: [],
      in_progress: [],
      review: [],
      done: [],
    };
    for (const t of tasks) map[t.status]?.push(t);
    return map;
  }, [tasks]);

  const wipLimits: Record<TaskStatus, number | null> = {
    backlog: null,
    todo: project.wip_todo,
    in_progress: project.wip_in_progress,
    review: project.wip_review,
    done: null,
  };

  const findColumn = (id: string | number): TaskStatus | null => {
    if (STATUS_ORDER.includes(id as TaskStatus)) return id as TaskStatus;
    const task = tasks.find((t) => t.id === id);
    return task ? task.status : null;
  };

  const onDragStart = (event: DragStartEvent) => {
    const task = tasks.find((t) => t.id === event.active.id);
    setActiveTask(task ?? null);
  };

  const onDragEnd = async (event: DragEndEvent) => {
    const { active, over } = event;
    setActiveTask(null);
    if (!over) return;

    const dragged = tasks.find((t) => t.id === active.id);
    if (!dragged) return;

    const fromStatus = dragged.status;
    const toStatus = findColumn(String(over.id));
    if (!toStatus) return;

    const columnTasks = byStatus[toStatus].filter((t) => t.id !== dragged.id);
    let newIndex = columnTasks.length;
    if (String(over.id) !== toStatus) {
      const overIndex = columnTasks.findIndex((t) => t.id === over.id);
      if (overIndex >= 0) newIndex = overIndex;
    }

    const reordered =
      fromStatus === toStatus
        ? arrayMove(
            byStatus[fromStatus].filter((t) => t.id !== dragged.id),
            byStatus[fromStatus].findIndex((t) => t.id === dragged.id),
            newIndex
          )
        : columnTasks;
    reordered.splice(newIndex, 0, dragged);

    // Optimistic update
    setTasks((prev) => {
      const next = prev.filter((t) => t.id !== dragged.id);
      const withPos = reordered.map((t, i) => ({ ...t, position: (i + 1) * 1000 }));
      return [...next, ...withPos];
    });

    // Persist: move + re-position tasks in target column
    try {
      await api.post(`/projects/${project.id}/tasks/${dragged.id}/move`, {
        status: toStatus,
        position: (newIndex + 1) * 1000,
        sprint_id: dragged.sprint_id,
      });
      const movers = reordered.filter((t) => t.id !== dragged.id);
      await Promise.all(
        movers.map((t, i) =>
          api.post(`/projects/${project.id}/tasks/${t.id}/move`, {
            status: toStatus,
            position: (i + 1) * 1000,
            sprint_id: t.sprint_id,
          })
        )
      );
      reloadProject();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Eroare la mutare");
      load();
    }
  };

  return (
    <div className="space-y-4">
      <DndContext
        sensors={sensors}
        collisionDetection={closestCorners}
        onDragStart={onDragStart}
        onDragEnd={onDragEnd}
      >
        <div className="kanban-scroll flex gap-4 overflow-x-auto pb-4">
          {STATUS_ORDER.map((status) => (
            <Column
              key={status}
              status={status}
              title={STATUS_LABELS[status]}
              tasks={byStatus[status]}
              wipLimit={wipLimits[status]}
              onAddTask={(s) => setEditing({ task: null, status: s })}
              onTaskClick={(t) => setEditing({ task: t, status: t.status })}
            />
          ))}
        </div>
        <DragOverlay>
          {activeTask && <TaskCard task={activeTask} onClick={() => {}} overlay />}
        </DragOverlay>
      </DndContext>

      {editing && (
        <TaskDialog
          project={project}
          task={editing.task}
          defaultStatus={editing.status}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            load();
            reloadProject();
          }}
        />
      )}
    </div>
  );
}
