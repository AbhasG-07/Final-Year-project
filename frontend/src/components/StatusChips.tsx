import type { AnalysisStatus, ClassificationStatus, ConfidenceBand, StageStatus } from "../types/api";
import { humanize } from "../lib/format";

const analysisStyles: Record<AnalysisStatus, string> = {
  draft: "chip-neutral",
  running: "chip-lilac",
  complete: "chip-ok",
  failed: "chip-warn",
};

export function AnalysisStatusChip({ status }: { status: AnalysisStatus }) {
  return (
    <span className={analysisStyles[status]}>
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          status === "complete"
            ? "bg-olive"
            : status === "running"
              ? "bg-lilac pulse-soft"
              : status === "failed"
                ? "bg-rust"
                : "bg-faint"
        }`}
      />
      {humanize(status)}
    </span>
  );
}

const stageStyles: Record<StageStatus, string> = {
  pending: "chip-neutral",
  running: "chip-lilac",
  complete: "chip-ok",
  failed: "chip-warn",
  skipped: "chip-neutral",
};

export function StageStatusChip({ status }: { status: StageStatus }) {
  return <span className={stageStyles[status]}>{humanize(status)}</span>;
}

const statusStyles: Record<ClassificationStatus, string> = {
  observed: "chip-lilac",
  measured: "chip-ok",
  inferred: "chip-neutral",
  unknown: "chip-warn",
};

export function ClassificationStatusChip({ status }: { status: ClassificationStatus }) {
  return <span className={statusStyles[status]}>{humanize(status)}</span>;
}

const confidenceCopy: Record<ConfidenceBand, { label: string; bars: number; tone: string }> = {
  high: { label: "High confidence", bars: 3, tone: "text-olive" },
  medium: { label: "Medium confidence", bars: 2, tone: "text-lilac-deep" },
  low: { label: "Low confidence", bars: 1, tone: "text-rust" },
};

export function ConfidenceBadge({ band, compact = false }: { band: ConfidenceBand; compact?: boolean }) {
  const copy = confidenceCopy[band];
  return (
    <span className={`inline-flex items-center gap-2 ${copy.tone}`} title="Ordinal visual-evidence band, not a calibrated probability">
      <span className="flex items-end gap-[2px]" aria-hidden="true">
        {[1, 2, 3].map((level) => (
          <span
            key={level}
            className={`w-[3px] rounded-full ${
              level <= copy.bars ? "bg-current" : "bg-current/20"
            }`}
            style={{ height: `${5 + level * 3}px` }}
          />
        ))}
      </span>
      {!compact && <span className="text-[10.5px] font-bold uppercase tracking-[0.08em]">{copy.label}</span>}
    </span>
  );
}

export function ReviewChip({ required }: { required: boolean }) {
  return required ? (
    <span className="chip-warn">
      <span className="h-1.5 w-1.5 rounded-full bg-rust" />
      Review
    </span>
  ) : (
    <span className="chip-ok">
      <span className="h-1.5 w-1.5 rounded-full bg-olive" />
      Clear
    </span>
  );
}
