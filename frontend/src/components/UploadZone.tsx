import { useId, useRef, useState } from "react";
import { ChevronDown, ImagePlus, Link2, Trash2, UploadCloud } from "lucide-react";
import type { ImageKind } from "../types/api";
import { classNames } from "../lib/format";

export interface PendingImage {
  localId: string;
  file: File;
  preview: string;
  sourceUrl: string;
  attribution: string;
}

export function UploadZone({
  kind,
  title,
  description,
  guidance,
  images,
  maxRemaining,
  onFiles,
  onRemove,
  onMetaChange,
  recommended = false,
}: {
  kind: ImageKind;
  title: string;
  description: string;
  guidance: string[];
  images: PendingImage[];
  maxRemaining: number;
  onFiles: (files: File[]) => void;
  onRemove: (localId: string) => void;
  onMetaChange: (localId: string, patch: Partial<Pick<PendingImage, "sourceUrl" | "attribution">>) => void;
  recommended?: boolean;
}) {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const disabled = maxRemaining <= 0;

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    onFiles(Array.from(files));
  };

  return (
    <section className="panel overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-line px-4 py-3.5">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-[12.5px] font-extrabold text-ink">{title}</h3>
            {recommended ? (
              <span className="chip-lilac !py-0.5">recommended</span>
            ) : (
              <span className="chip-neutral !py-0.5">optional</span>
            )}
          </div>
          <p className="mt-0.5 text-[11px] leading-relaxed text-muted">{description}</p>
        </div>
        <span className="text-[10px] font-bold text-faint">{images.length} added</span>
      </div>

      <div className="p-4">
        <div
          className={classNames(
            "relative rounded-xl border border-dashed px-4 py-5 transition",
            dragging ? "border-lilac bg-lilac-mist" : "border-line bg-paper/50",
            disabled && "opacity-50",
          )}
          onDragOver={(event) => {
            event.preventDefault();
            if (!disabled) setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(event) => {
            event.preventDefault();
            setDragging(false);
            if (!disabled) handleFiles(event.dataTransfer.files);
          }}
        >
          <input
            id={inputId}
            ref={inputRef}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            multiple
            className="sr-only"
            disabled={disabled}
            onChange={(event) => {
              handleFiles(event.target.files);
              event.target.value = "";
            }}
          />
          <div className="flex flex-wrap items-center gap-3">
            <span className="grid h-9 w-9 place-items-center rounded-lg border border-line bg-surface text-lilac-deep">
              <UploadCloud size={16} />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[11.5px] font-semibold text-graphite">
                {disabled ? "Image limit reached" : "Drop images here, or choose files"}
              </p>
              <p className="text-[10px] text-faint">JPEG, PNG, WebP · up to {maxRemaining} more</p>
            </div>
            <button
              type="button"
              className="btn-secondary !px-3 !py-1.5 !text-[11px]"
              disabled={disabled}
              onClick={() => inputRef.current?.click()}
            >
              <ImagePlus size={13} /> Choose files
            </button>
          </div>
        </div>

        <ul className="mt-2.5 space-y-1">
          {guidance.map((item) => (
            <li key={item} className="flex items-start gap-1.5 text-[10.5px] leading-relaxed text-faint">
              <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-wheat" />
              {item}
            </li>
          ))}
        </ul>

        {images.length > 0 && (
          <div className="mt-4 space-y-2.5">
            {images.map((image) => (
              <div key={image.localId} className="rounded-xl border border-line bg-surface p-2.5">
                <div className="flex items-start gap-3">
                  <img
                    src={image.preview}
                    alt={image.file.name}
                    className="h-16 w-20 shrink-0 rounded-lg border border-line object-cover"
                  />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[11.5px] font-bold text-ink">{image.file.name}</p>
                    <p className="mt-0.5 text-[10px] text-faint">
                      {(image.file.size / 1024 / 1024).toFixed(2)} MB
                    </p>
                    <details className="group mt-1">
                      <summary className="inline-flex cursor-pointer list-none items-center gap-1 text-[10px] font-bold text-lilac-deep [&::-webkit-details-marker]:hidden">
                        <Link2 size={11} /> Source & attribution
                        <ChevronDown size={10} className="transition group-open:rotate-180" />
                      </summary>
                      <div className="mt-1.5 grid gap-1.5 sm:grid-cols-2">
                        <input
                          className="input !py-1.5 !text-[10.5px]"
                          placeholder="Source URL"
                          value={image.sourceUrl}
                          onChange={(event) => onMetaChange(image.localId, { sourceUrl: event.target.value })}
                        />
                        <input
                          className="input !py-1.5 !text-[10.5px]"
                          placeholder="Attribution / photographer"
                          value={image.attribution}
                          onChange={(event) => onMetaChange(image.localId, { attribution: event.target.value })}
                        />
                      </div>
                    </details>
                  </div>
                  <button
                    type="button"
                    className="grid h-8 w-8 shrink-0 place-items-center rounded-lg border border-line text-faint transition hover:border-rust/30 hover:bg-rust-soft hover:text-rust"
                    onClick={() => onRemove(image.localId)}
                    aria-label={`Remove ${image.file.name}`}
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

export const UPLOAD_CONFIG: Record<
  ImageKind,
  { title: string; description: string; guidance: string[]; recommended: boolean }
> = {
  full_garment: {
    title: "Full-garment overview",
    description: "Silhouette, drape, print placement, and garment category.",
    guidance: [
      "Lay the garment flat or on a mannequin; use diffused, neutral lighting.",
      "A plain background helps separate the garment from its surroundings.",
      "Not sufficient on its own for fine weave or stitch identification.",
    ],
    recommended: false,
  },
  macro_fabric: {
    title: "Macro fabric close-ups",
    description: "Primary evidence for structure, weave, knit, weight, and surface finish.",
    guidance: [
      "Shoot 5–10 cm from the surface so individual yarns are discernible.",
      "Use a ring light or diffused directional light; avoid glare and harsh shadows.",
      "Include the warp-dominant face and, if possible, the reverse side.",
      "One image cannot resolve a weave repeat reliably — add two or more angles.",
    ],
    recommended: true,
  },
  seam_detail: {
    title: "Seam & construction detail",
    description: "Primary evidence for stitch type, seam class, and edge neatening.",
    guidance: [
      "Photograph the major inside and outside seams: side, shoulder, hem, armhole.",
      "Turn the garment inside out to show seam allowance and overlocking.",
      "Include a close-up of the stitch path, not just the seam line.",
    ],
    recommended: false,
  },
};

export function uploadKindLabel(kind: ImageKind): string {
  return UPLOAD_CONFIG[kind].title;
}
