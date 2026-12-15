import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowRight, Check, Cpu, Image as ImageIcon, Loader2, RotateCcw, ScanLine, ShieldCheck, TriangleAlert } from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { ErrorBanner, InfoNote } from "../components/ui";
import { StageTimeline } from "../components/StageTimeline";
import { api, formatError } from "../services/api";
import type { AnalysisRecord, StatusResponse } from "../types/api";
import { humanize, sanitizeModelText } from "../lib/format";

export default function AnalysisRun() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [record, setRecord] = useState<AnalysisRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [retrying, setRetrying] = useState(false);
  const redirected = useRef(false);

  useEffect(() => {
    let cancelled = false;
    let timer: number | undefined;

    const poll = async () => {
      try {
        const [nextStatus, nextRecord] = await Promise.all([api.getStatus(id), api.getAnalysis(id)]);
        if (cancelled) return;
        setStatus(nextStatus);
        setRecord(nextRecord);
        setError(null);
        if (nextStatus.status === "complete") {
          if (!redirected.current) {
            redirected.current = true;
            timer = window.setTimeout(() => navigate(`/analyses/${id}/classification`, { replace: true }), 1100);
          }
          return;
        }
        if (nextStatus.status === "failed") return;
      } catch (err) {
        if (!cancelled) setError(formatError(err));
      }
      if (!cancelled) timer = window.setTimeout(poll, 1500);
    };

    void poll();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [id, navigate]);

  const retry = async () => {
    setRetrying(true);
    setError(null);
    try {
      await api.retryAnalysis(id);
      redirected.current = false;
      window.location.reload();
    } catch (err) {
      setError(formatError(err));
      setRetrying(false);
    }
  };

  const complete = status?.status === "complete";
  const failed = status?.status === "failed";
  const progress = status?.progress ?? 0;

  return (
    <div className="shell py-8 lg:py-10">
      <PageHeader
        back={{ to: "/history", label: "History" }}
        eyebrow="Analysis progress"
        title={record?.title ?? "Preparing analysis"}
        description={`Sample ${id} · ${record?.is_fixture ? "Demonstration fixture" : record ? "Hosted inference" : "Analysis pending"}`}
        actions={
          complete ? (
            <Link to={`/analyses/${id}/classification`} className="btn-lilac">
              View classification <ArrowRight size={14} />
            </Link>
          ) : undefined
        }
      />

      {error && <div className="mb-5"><ErrorBanner message={error} /></div>}

      <div className="grid gap-4 lg:grid-cols-[1.35fr_0.65fr]">
        <section className="panel relative overflow-hidden p-6 sm:p-7">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="eyebrow">{failed ? "Interrupted" : complete ? "Complete" : "Running"}</div>
              <h2 className="display mt-1.5 text-[24px]">
                {failed
                  ? "The pipeline stopped before a report was produced."
                  : complete
                    ? "Specification ready."
                    : "Inspecting photographs and applying engineering rules…"}
              </h2>
            </div>
            <div className="relative grid h-20 w-20 place-items-center">
              <svg viewBox="0 0 44 44" className="absolute inset-0 h-full w-full -rotate-90">
                <circle cx="22" cy="22" r="19" fill="none" stroke="#E4DDD0" strokeWidth="2.5" />
                <circle
                  cx="22"
                  cy="22"
                  r="19"
                  fill="none"
                  stroke={failed ? "#A5643F" : "#6F5F99"}
                  strokeWidth="2.5"
                  strokeLinecap="round"
                  strokeDasharray={`${2 * Math.PI * 19}`}
                  strokeDashoffset={`${2 * Math.PI * 19 * (1 - progress / 100)}`}
                  style={{ transition: "stroke-dashoffset 700ms ease" }}
                />
              </svg>
              <span className="font-display text-[18px] font-semibold">{failed ? "—" : `${progress}%`}</span>
            </div>
          </div>

          {!failed && (
            <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-line/70">
              <div
                className="h-full rounded-full bg-lilac-deep transition-all duration-700"
                style={{ width: `${progress}%` }}
              />
            </div>
          )}

          <div className="mt-6 rounded-xl border border-line bg-paper/50 p-4">
            {status ? (
              <StageTimeline stages={status.stages} />
            ) : (
              <div className="flex items-center gap-2 py-4 text-[12px] text-muted">
                <Loader2 size={14} className="animate-spin text-lilac" /> Starting the pipeline…
              </div>
            )}
          </div>

          {failed && (
            <div className="mt-4">
              <ErrorBanner
                message={sanitizeModelText(status?.error, "The analysis failed. Review the stage error and retry.")}
                action={
                  <button type="button" className="btn-primary !px-3 !py-1.5 !text-[11px]" onClick={retry} disabled={retrying}>
                    {retrying ? <Loader2 size={12} className="animate-spin" /> : <RotateCcw size={12} />}
                    Retry pipeline
                  </button>
                }
              />
              <div className="mt-3 flex flex-wrap gap-2">
                <Link to="/analyses/new" className="btn-secondary !text-[11px]">Start a new sample</Link>
                <Link to="/system" className="btn-ghost !text-[11px]">Check provider setup</Link>
              </div>
            </div>
          )}

          {complete && (
            <div className="mt-4 flex items-center gap-3 rounded-xl border border-olive/25 bg-olive-soft px-4 py-3">
              <span className="grid h-8 w-8 place-items-center rounded-full bg-olive text-white">
                <Check size={16} strokeWidth={3} />
              </span>
              <div>
                <p className="text-[12px] font-bold text-olive">Classification, rules, and report are stored.</p>
                <p className="text-[10.5px] text-olive/80">Opening the classification view…</p>
              </div>
            </div>
          )}

          <div className="mt-5 grid gap-2 sm:grid-cols-3">
            {[
              [ScanLine, "Stage 1", "Evidence-linked classification"],
              [Cpu, "Stage 2", "Deterministic recommendations"],
              [ShieldCheck, "Stage 3", "Fixed-template report"],
            ].map(([Icon, label, description]) => {
              const Component = Icon as typeof ScanLine;
              return (
                <div key={String(label)} className="rounded-lg border border-line bg-surface px-3 py-2.5">
                  <Component size={13} className="text-lilac-deep" />
                  <p className="mt-1.5 text-[10px] font-bold uppercase tracking-[0.1em] text-faint">{String(label)}</p>
                  <p className="mt-0.5 text-[10.5px] leading-snug text-muted">{String(description)}</p>
                </div>
              );
            })}
          </div>
        </section>

        <aside className="space-y-4">
          <div className="panel p-5">
            <div className="flex items-center justify-between">
              <div className="eyebrow">Input images</div>
              <span className="text-[10px] font-bold text-faint">{record?.images.length ?? 0}</span>
            </div>
            {record?.images.length ? (
              <div className="mt-3 grid grid-cols-3 gap-2">
                {record.images.map((image) => (
                  <div key={image.id}>
                    <img
                      src={api.imageUrl(id, image.id, true)}
                      alt={image.filename}
                      className="aspect-square w-full rounded-lg border border-line object-cover"
                    />
                    <p className="mt-1 truncate text-[8.5px] text-faint">{humanize(image.kind)}</p>
                  </div>
                ))}
              </div>
            ) : (
              <div className="mt-3 flex items-center gap-2 rounded-lg border border-dashed border-line px-3 py-5 text-[10.5px] text-faint">
                <ImageIcon size={14} /> Loading images…
              </div>
            )}
            {record && (
              <dl className="mt-4 space-y-1.5 border-t border-line pt-3 text-[10.5px]">
                <div className="flex justify-between gap-3">
                  <dt className="text-faint">Garment</dt>
                  <dd className="font-semibold text-graphite">{humanize(record.metadata.garment_category)}</dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-faint">Measured GSM</dt>
                  <dd className="font-semibold text-graphite">
                    {record.metadata.fabric_gsm ? `${record.metadata.fabric_gsm} g/m²` : "Not supplied"}
                  </dd>
                </div>
                <div className="flex justify-between gap-3">
                  <dt className="text-faint">Declared fibre</dt>
                  <dd className="max-w-[60%] truncate text-right font-semibold text-graphite">
                    {record.metadata.declared_material || "Not supplied"}
                  </dd>
                </div>
              </dl>
            )}
          </div>

          <InfoNote>
            <span className="flex items-start gap-2">
              <TriangleAlert size={13} className="mt-0.5 shrink-0" />
              Classification may take 10–60 seconds. The model is allowed to return <strong>unknown</strong>;
              a complete run does not mean every property was resolved.
            </span>
          </InfoNote>

          <div className="panel p-5">
            <div className="eyebrow">Can I leave?</div>
            <p className="mt-1.5 text-[11px] leading-relaxed text-muted">
              The job runs in the backend and is stored in SQLite. You can close this tab and reopen the analysis
              from history; the stage status will still be accurate.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
