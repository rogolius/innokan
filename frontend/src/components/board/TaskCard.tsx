import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import { CalendarDays, CheckSquare, MessageSquare, Paperclip } from "lucide-react";

import type { Task } from "@/lib/types";
import { cn, formatDate, initials } from "@/lib/utils";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";

interface TaskCardProps {
  task: Task;
  onClick: () => void;
  overlay?: boolean;
}

export function TaskCard({ task, onClick, overlay }: TaskCardProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({
    id: task.id,
    data: { task },
  });

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
  };

  return (
    <div
      ref={setNodeRef}
      style={style}
      data-testid="task-card"
      {...attributes}
      {...listeners}
      onClick={onClick}
      className={cn(
        "cursor-grab rounded-md border bg-card p-3 text-left shadow-sm transition-shadow hover:shadow-md active:cursor-grabbing",
        isDragging && "opacity-40",
        overlay && "rotate-2 shadow-lg"
      )}
    >
      <div className="mb-2 flex flex-wrap gap-1">
        {task.epic_name && (
          <span
            className="rounded-full px-2 py-0.5 text-[10px] font-semibold text-white"
            style={{ backgroundColor: task.epic_color ?? "#8b5cf6" }}
          >
            {task.epic_name}
          </span>
        )}
        {task.labels.map((l) => (
          <span
            key={l.id}
            className="rounded-full px-2 py-0.5 text-[10px] font-medium text-white"
            style={{ backgroundColor: l.color }}
          >
            {l.name}
          </span>
        ))}
      </div>
      <p className="text-sm font-medium leading-snug">{task.title}</p>
      <div className="mt-2 flex items-center gap-3 text-xs text-muted-foreground">
        {task.story_points != null && (
          <Badge variant="secondary" className="h-5 px-1.5 text-[10px]">
            {task.story_points}p
          </Badge>
        )}
        {task.due_date && (
          <span className="flex items-center gap-1">
            <CalendarDays className="h-3 w-3" />
            {formatDate(task.due_date)}
          </span>
        )}
        <span className="flex items-center gap-1">
          <MessageSquare className="h-3 w-3" /> {task.comments_count}
        </span>
        <span className="flex items-center gap-1">
          <Paperclip className="h-3 w-3" /> {task.attachments_count}
        </span>
        {task.checklist_total > 0 && (
          <span className="flex items-center gap-1">
            <CheckSquare className="h-3 w-3" /> {task.checklist_done}/{task.checklist_total}
          </span>
        )}
        <span className="ml-auto">
          {task.assignee ? (
            <Avatar className="h-6 w-6">
              <AvatarFallback
                className="text-[10px] text-white"
                style={{ backgroundColor: task.assignee.avatar_color }}
              >
                {initials(task.assignee.name)}
              </AvatarFallback>
            </Avatar>
          ) : (
            <span className="flex h-6 w-6 items-center justify-center rounded-full border border-dashed text-[10px]">
              ?
            </span>
          )}
        </span>
      </div>
    </div>
  );
}
