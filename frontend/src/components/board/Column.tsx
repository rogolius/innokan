import { useDroppable } from "@dnd-kit/core";
import { SortableContext, verticalListSortingStrategy } from "@dnd-kit/sortable";
import { AlertTriangle, Plus } from "lucide-react";

import type { Task, TaskStatus } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { TaskCard } from "./TaskCard";

const STATUS_STYLES: Record<TaskStatus, string> = {
  backlog: "border-t-slate-400",
  todo: "border-t-blue-500",
  in_progress: "border-t-amber-500",
  review: "border-t-purple-500",
  done: "border-t-green-500",
};

interface ColumnProps {
  status: TaskStatus;
  title: string;
  tasks: Task[];
  wipLimit: number | null;
  onAddTask: (status: TaskStatus) => void;
  onTaskClick: (task: Task) => void;
}

export function Column({ status, title, tasks, wipLimit, onAddTask, onTaskClick }: ColumnProps) {
  const { setNodeRef, isOver } = useDroppable({ id: status, data: { status } });
  const overLimit = wipLimit != null && tasks.length > wipLimit;

  return (
    <div className="flex w-72 shrink-0 flex-col rounded-lg border bg-muted/30">
      <div className={cn("rounded-t-lg border-t-4 bg-background/60 p-3", STATUS_STYLES[status])}>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-semibold">{title}</h3>
            <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
              {tasks.length}
              {wipLimit != null && ` / ${wipLimit}`}
            </span>
            {overLimit && (
              <span title="Limita WIP depășită!">
                <AlertTriangle className="h-4 w-4 text-destructive" />
              </span>
            )}
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="h-7 w-7"
            data-testid={`add-task-${status}`}
            onClick={() => onAddTask(status)}
          >
            <Plus className="h-4 w-4" />
          </Button>
        </div>
      </div>
      <SortableContext items={tasks.map((t) => t.id)} strategy={verticalListSortingStrategy}>
        <div
          ref={setNodeRef}
          className={cn(
            "kanban-scroll flex min-h-[120px] flex-1 flex-col gap-2 overflow-y-auto p-2",
            isOver && "bg-accent/50"
          )}
        >
          {tasks.map((task) => (
            <TaskCard key={task.id} task={task} onClick={() => onTaskClick(task)} />
          ))}
          {tasks.length === 0 && (
            <div className="flex flex-1 items-center justify-center py-6 text-xs text-muted-foreground">
              Trage un task aici
            </div>
          )}
        </div>
      </SortableContext>
    </div>
  );
}
