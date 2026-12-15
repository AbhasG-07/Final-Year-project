import type { ReactNode } from "react";
import { AlertTriangle, ArrowRight, Loader2 } from "lucide-react";
import { Link } from "react-router-dom";
import { sanitizeModelText } from "../lib/format";

export function ErrorBanner({
  message,
  onRetry,
  action,
}: {
  message: string;
  onRetry?: () => void;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-start gap-3 rounded-xl border border-rust/25 bg-rust-soft px-4 py-3.5 text-[12.5px] text-[#7a4326]">
      <AlertTriangle size={16} className="mt-0.5 shrink-0" />
      <div className="min-w-0 flex-1">
        <p className="font-bold">Something needs attention</p>
        <p className="mt-0.5 leading-relaxed">{sanitizeModelText(message)}</p>
      </div>
      <div className="flex items-center gap-2">
        {action}
        {onRetry && (
          <button type="button" className="btn-secondary !px-3 !py-1.5 !text-[11px]" onClick={onRetry}>
            Try again
          </button>
        )}
      </div>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  actionLabel,
  actionTo,
  children,
}: {
  icon: ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
  children?: ReactNode;
}) {
  return (
    <div className="panel flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="grid h-12 w-12 place-items-center rounded-xl border border-line bg-lilac-mist text-lilac-deep">
        {icon}
      </div>
      <h3 className="display mt-4 text-[19px]">{title}</h3>
      <p className="mt-1.5 max-w-md text-[12.5px] leading-relaxed text-muted">{description}</p>
      {children}
      {actionLabel && actionTo && (
        <Link to={actionTo} className="btn-primary mt-5">
          {actionLabel} <ArrowRight size={14} />
        </Link>
      )}
    </div>
  );
}

export function LoadingPanel({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="panel flex items-center justify-center gap-3 px-6 py-16 text-[12.5px] text-muted">
      <Loader2 size={16} className="animate-spin text-lilac" />
      {label}
    </div>
  );
}

export function InfoNote({ children, tone = "lilac" }: { children: ReactNode; tone?: "lilac" | "warm" }) {
  return (
    <div
      className={
        tone === "warm"
          ? "rounded-xl border border-wheat/60 bg-[#FBF5E9] px-4 py-3 text-[11.5px] leading-relaxed text-[#6b5630]"
          : "rounded-xl border border-lilac/20 bg-lilac-mist px-4 py-3 text-[11.5px] leading-relaxed text-lilac-deep"
      }
    >
      {children}
    </div>
  );
}

export function SectionTitle({
  index,
  title,
  description,
  right,
}: {
  index?: string;
  title: string;
  description?: string;
  right?: ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div>
        <div className="flex items-baseline gap-2">
          {index && <span className="font-display text-[12px] font-semibold text-lilac">{index}</span>}
          <h2 className="display text-[21px] leading-tight">{title}</h2>
        </div>
        {description && <p className="mt-1 max-w-2xl text-[12px] leading-relaxed text-muted">{description}</p>}
      </div>
      {right}
    </div>
  );
}

export function KeyValue({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="border-b border-line/70 py-2.5 last:border-0">
      <dt className="text-[10px] font-bold uppercase tracking-[0.12em] text-faint">{label}</dt>
      <dd className="mt-0.5 text-[12.5px] font-medium text-graphite">{value || "—"}</dd>
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-md bg-line/60 ${className}`} />;
}
