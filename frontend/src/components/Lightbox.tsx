import { useEffect } from "react";
import { X } from "lucide-react";
import type { ImageAsset } from "../types/api";
import { humanize } from "../lib/format";
import { api } from "../services/api";

export function Lightbox({
  analysisId,
  images,
  activeId,
  onClose,
}: {
  analysisId: string;
  images: ImageAsset[];
  activeId: string | null;
  onClose: () => void;
}) {
  const active = images.find((image) => image.id === activeId) ?? null;

  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, [onClose]);

  if (!active) return null;
  return (
    <div
      className="fixed inset-0 z-[80] flex items-center justify-center bg-ink/70 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label={`Image preview: ${active.filename}`}
      onClick={onClose}
    >
      <div className="relative max-h-[92vh] w-full max-w-5xl overflow-hidden rounded-2xl bg-surface shadow-lift" onClick={(event) => event.stopPropagation()}>
        <button
          type="button"
          className="absolute right-3 top-3 z-10 grid h-9 w-9 place-items-center rounded-full bg-ink/70 text-white transition hover:bg-ink"
          onClick={onClose}
          aria-label="Close image preview"
        >
          <X size={16} />
        </button>
        <div className="flex max-h-[72vh] items-center justify-center bg-[#1e1c18]">
          <img
            src={api.imageUrl(analysisId, active.id)}
            alt={active.filename}
            className="max-h-[72vh] w-auto max-w-full object-contain"
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3 px-5 py-4">
          <div>
            <div className="eyebrow">{humanize(active.kind)}</div>
            <p className="mt-0.5 text-[13px] font-bold text-ink">{active.filename}</p>
            {(active.attribution || active.source_url) && (
              <p className="mt-0.5 max-w-2xl truncate text-[10.5px] text-faint">
                {active.attribution || active.source_url}
              </p>
            )}
          </div>
          <span className="text-[10.5px] text-faint">
            {active.width} × {active.height} px · {(active.size_bytes / 1024).toFixed(0)} KB
          </span>
        </div>
      </div>
    </div>
  );
}

export function ImageStrip({
  analysisId,
  images,
  onOpen,
  compact = false,
}: {
  analysisId: string;
  images: ImageAsset[];
  onOpen: (id: string) => void;
  compact?: boolean;
}) {
  if (!images.length) return null;
  return (
    <div className="flex flex-wrap gap-2">
      {images.map((image) => (
        <button
          key={image.id}
          type="button"
          onClick={() => onOpen(image.id)}
          className="group relative overflow-hidden rounded-lg border border-line bg-paper"
          title={`${humanize(image.kind)} · ${image.filename}`}
        >
          <img
            src={api.imageUrl(analysisId, image.id, true)}
            alt={image.filename}
            className={`${compact ? "h-14 w-14" : "h-20 w-24"} object-cover transition group-hover:scale-[1.03]`}
          />
          <span className="absolute inset-x-0 bottom-0 truncate bg-ink/55 px-1.5 py-0.5 text-left text-[8.5px] font-semibold text-white">
            {humanize(image.kind)}
          </span>
        </button>
      ))}
    </div>
  );
}
