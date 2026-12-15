import { useEffect, useState } from "react";
import { Outlet, useNavigate, useOutletContext, useParams } from "react-router-dom";
import { Download, FileJson, Image as ImageIcon, Loader2, RefreshCw, Trash2, TriangleAlert } from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { AnalysisTabs } from "../components/AnalysisTabs";
import { AnalysisStatusChip } from "../components/StatusChips";
import { ErrorBanner, LoadingPanel } from "../components/ui";
import { Lightbox } from "../components/Lightbox";
import { api, formatError } from "../services/api";
import type { AnalysisRecord } from "../types/api";
import { formatDate, humanize, sanitizeModelText } from "../lib/format";

export interface AnalysisContextValue {
  record: AnalysisRecord;
  reload: () => Promise<void>;
  openImage: (imageId: string) => void;
}

export function useAnalysisContext(): AnalysisContextValue {
  return useOutletContext<AnalysisContextValue>();
}

export default function AnalysisDetail() {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const [record, setRecord] = useState<AnalysisRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeImage, setActiveImage] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const reload = async () => {
    try {
      const next = await api.getAnalysis(id);
      setRecord(next);
      setError(null);
    } catch (err) {
      setError(formatError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    setLoading(true);
    void reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => {
    if (record?.status !== "running") return;
    const timer = window.setInterval(() => void reload(), 2000);
    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [record?.status, id]);

  const remove = async () => {
    if (!record) return;
    if (!window.confirm(`Delete “${record.title}” and its images? This cannot be undone.`)) return;
    setDeleting(true);
    try {
      await api.deleteAnalysis(record.id);
      navigate("/history", { replace: true });
    } catch (err) {
      setError(formatError(err));
      setDeleting(false);
    }
  };

  const rerun = async () => {
    if (!record) return;
    setError(null);
    try {
      await api.retryAnalysis(record.id);
      navigate(`/analyses/${record.id}/run`);
    } catch (err) {
      setError(formatError(err));
    }
  };

  if (loading && !record) {
    return (
      <div className="shell py-10">
        <LoadingPanel label="Loading analysis…" />
      </div>
    );
  }

  if (!record) {
    return (
      <div className="shell py-10">
        <ErrorBanner message={error ?? "Analysis not found."} />
        <button type="button" className="btn-secondary mt-4" onClick={() => navigate("/history")}>
          Back to history
        </button>
      </div>
    );
  }

  const reviewCount = record.classification
    ? record.classification.review_flags.length +
      [
        record.classification.structure,
        record.classification.weave,
        record.classification.knit,
        record.classification.weight,
      ].filter((item) => item.human_review_required).length +
      record.classification.surface_finishes.filter((item) => item.human_review_required).length +
      record.classification.stitches.filter((item) => item.human_review_required).length
    : 0;

  return (
    <div className="shell py-8 lg:py-9">
      <PageHeader
        back={{ to: "/history", label: "History" }}
        eyebrow="Garment analysis"
        title={record.title}
        description={`${record.images.length} images · created ${formatDate(record.created_at)} · ${record.is_fixture ? "Demonstration fixture" : "Hosted inference"}`}
        actions={
          <>
            <AnalysisStatusChip status={record.status} />
            {record.status === "complete" && (
              <>
                <a href={api.pdfUrl(record.id)} className="btn-secondary !text-[11.5px]" download>
                  <Download size={13} /> PDF
                </a>
                <a href={api.jsonUrl(record.id)} className="btn-ghost !text-[11.5px]" download>
                  <FileJson size={13} /> JSON
                </a>
              </>
            )}
            {(record.status === "failed" || record.status === "draft") && (
              <button type="button" className="btn-primary !text-[11.5px]" onClick={rerun}>
                <RefreshCw size={13} /> Run
              </button>
            )}
            <button type="button" className="btn-ghost !px-2.5 !text-[11.5px]" onClick={remove} disabled={deleting} aria-label="Delete analysis">
              {deleting ? <Loader2 size={14} className="animate-spin" /> : <Trash2 size={14} />}
            </button>
          </>
        }
      />

      {error && <div className="mb-4"><ErrorBanner message={error} onRetry={reload} /></div>}

      {record.status === "failed" && (
        <div className="mb-5">
          <ErrorBanner
            message={sanitizeModelText(`${record.failed_stage ? `Stage “${humanize(record.failed_stage)}” failed. ` : ""}${record.error ?? "Unknown error."}`)}
            action={<button type="button" className="btn-primary !px-3 !py-1.5 !text-[11px]" onClick={rerun}>Retry</button>}
          />
        </div>
      )}

      {record.is_fixture && (
        <div className="mb-5 flex items-center gap-2 rounded-xl border border-wheat/60 bg-[#FBF5E9] px-4 py-2.5 text-[11px] text-[#6b5630]">
          <TriangleAlert size={14} /> Demonstration fixture: these results were not produced by a hosted model.
        </div>
      )}

      <div className="mb-5 flex flex-wrap items-center gap-2">
        <span className="chip-neutral">
          <ImageIcon size={11} /> {record.images.length} images
        </span>
        {record.images.slice(0, 8).map((image) => (
          <button
            key={image.id}
            type="button"
            className="group relative overflow-hidden rounded-lg border border-line"
            onClick={() => setActiveImage(image.id)}
            title={humanize(image.kind)}
          >
            <img
              src={api.imageUrl(record.id, image.id, true)}
              alt={image.filename}
              className="h-12 w-14 object-cover transition group-hover:scale-105"
            />
          </button>
        ))}
      </div>

      <AnalysisTabs reviewCount={reviewCount} />

      <Outlet context={{ record, reload, openImage: setActiveImage } satisfies AnalysisContextValue} />

      <Lightbox
        analysisId={record.id}
        images={record.images}
        activeId={activeImage}
        onClose={() => setActiveImage(null)}
      />
    </div>
  );
}
