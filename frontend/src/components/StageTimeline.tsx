import { Check, CircleDashed, Loader2, X } from "lucide-react";
import type { PipelineStages, StageState } from "../types/api";
import { formatRelative, sanitizeModelText } from "../lib/format";

function StageIcon({ stage }: { stage: StageState }) {
  if (stage.status === "complete") return <Check size={14} strokeWidth={3} />;
  if (stage.status === "running") return <Loader2 size={14} className="animate-spin" />;
  if (stage.status === "failed") return <X size={14} strokeWidth={3} />;
  return <CircleDashed size={14} />;
}

export function StageTimeline({
  stages,
  compact = false,
}: {
  stages: PipelineStages;
  compact?: boolean;
}) {
  const items = [stages.classification, stages.rules, stages.report];
  return (
    <div className="space-y-0">
      {items.map((stage, index) => (
        <div key={stage.key} className="relative flex gap-3.5 pb-5 last:pb-0">
          {index < items.length - 1 && (
            <span
              className={`absolute left-[13px] top-7 h-[calc(100%-18px)] w-px ${
                stage.status === "complete" ? "bg-olive/40" : "bg-line"
              }`}
            />
          )}
          <span
            className={`relative z-10 grid h-7 w-7 shrink-0 place-items-center rounded-full border ${
              stage.status === "complete"
                ? "border-olive/30 bg-olive-soft text-olive"
                : stage.status === "running"
                  ? "border-lilac/30 bg-lilac-soft text-lilac-deep"
                  : stage.status === "failed"
                    ? "border-rust/30 bg-rust-soft text-rust"
                    : "border-line bg-paper text-faint"
            }`}
          >
            <StageIcon stage={stage} />
          </span>
          <div className="min-w-0 flex-1 pt-0.5">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-[12.5px] font-bold text-ink">{stage.label}</p>
              {!compact && stage.duration_ms !== null && (
                <span className="text-[10px] font-semibold text-faint">{(stage.duration_ms / 1000).toFixed(1)} s</span>
              )}
            </div>
            <p className="mt-0.5 text-[11px] leading-relaxed text-muted">
              {stage.error
                ? sanitizeModelText(stage.error)
                : stage.message
                  ? sanitizeModelText(stage.message)
                  : stage.status === "running"
                    ? "Working…"
                    : stage.status === "complete"
                      ? `Completed ${stage.completed_at ? formatRelative(stage.completed_at) : ""}`
                      : stage.status === "pending"
                        ? "Queued"
                        : "—"}
            </p>
          </div>
        </div>
      ))}
    </div>
  );
}
