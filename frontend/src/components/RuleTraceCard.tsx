import { ChevronDown, CircleAlert } from "lucide-react";
import type { RuleTrace } from "../types/api";
import { humanize } from "../lib/format";

const categoryTone: Record<RuleTrace["category"], string> = {
  machine: "chip-lilac",
  process: "chip-neutral",
  construction: "chip-neutral",
  constraint: "chip-warn",
  evidence: "chip-warn",
};

export function RuleTraceCard({ trace, defaultOpen = false }: { trace: RuleTrace; defaultOpen?: boolean }) {
  return (
    <details className="group border-b border-line/80 last:border-0" open={defaultOpen}>
      <summary className="flex cursor-pointer list-none items-start gap-3 px-4 py-3.5 transition hover:bg-lilac-mist/40 [&::-webkit-details-marker]:hidden">
        <span className="mt-0.5 shrink-0 rounded-md border border-line bg-paper px-1.5 py-0.5 font-mono text-[9.5px] font-bold text-muted">
          {trace.rule_id}
        </span>
        <span className="min-w-0 flex-1">
          <span className="flex flex-wrap items-center gap-2">
            <span className="text-[12.5px] font-bold text-ink">{trace.title}</span>
            <span className={categoryTone[trace.category]}>{trace.category}</span>
            {trace.human_confirmation_required && (
              <span className="inline-flex items-center gap-1 text-[9.5px] font-bold uppercase tracking-[0.06em] text-rust">
                <CircleAlert size={11} /> Confirm
              </span>
            )}
          </span>
          <span className="mt-1 block text-[11.5px] leading-relaxed text-muted">{trace.recommendation}</span>
        </span>
        <ChevronDown size={14} className="mt-1 shrink-0 text-faint transition group-open:rotate-180" />
      </summary>
      <div className="space-y-3 bg-paper/40 px-4 pb-4 pl-[4.4rem] pt-0">
        <div>
          <p className="text-[9.5px] font-bold uppercase tracking-[0.14em] text-faint">Engineering rationale</p>
          <p className="mt-1 text-[11.5px] leading-relaxed text-graphite">{trace.rationale}</p>
        </div>
        {trace.assumptions.length > 0 && (
          <div>
            <p className="text-[9.5px] font-bold uppercase tracking-[0.14em] text-faint">Assumptions</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[11px] leading-relaxed text-muted">
              {trace.assumptions.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          </div>
        )}
        {trace.missing_information.length > 0 && (
          <div>
            <p className="text-[9.5px] font-bold uppercase tracking-[0.14em] text-faint">Missing information</p>
            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[11px] leading-relaxed text-[#7a5a34]">
              {trace.missing_information.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          </div>
        )}
        <div className="flex flex-wrap items-start justify-between gap-2 border-t border-line/60 pt-2.5">
          <p className="text-[10px] leading-relaxed text-faint">
            <span className="font-bold uppercase tracking-[0.08em]">Source:</span> {trace.source}
          </p>
          {Object.keys(trace.inputs_used).length > 0 && (
            <p className="font-mono text-[9.5px] text-faint">
              {Object.entries(trace.inputs_used)
                .map(([key, value]) => `${humanize(key)}=${String(value)}`)
                .join(" · ")}
            </p>
          )}
        </div>
      </div>
    </details>
  );
}
