import { AlertCircle, ImageOff } from "lucide-react";
import type { ImageAsset, PropertyAssessment } from "../types/api";
import { humanize, sanitizeModelText } from "../lib/format";
import { ClassificationStatusChip, ConfidenceBadge, ReviewChip } from "./StatusChips";
import { ImageStrip } from "./Lightbox";

export function PropertyCard({
  analysisId,
  property,
  images,
  onOpenImage,
}: {
  analysisId: string;
  property: PropertyAssessment;
  images: ImageAsset[];
  onOpenImage: (id: string) => void;
}) {
  const isUnknown = property.value === "unknown" || property.value === "not_applicable";
  const evidenceImageIds = Array.from(new Set(property.evidence.flatMap((item) => item.image_ids)));
  const evidenceImages = images.filter((image) => evidenceImageIds.includes(image.id));

  return (
    <article className="panel flex h-full flex-col p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="eyebrow">{property.property}</div>
          <div
            className={`mt-1.5 font-display text-[25px] font-semibold leading-none tracking-[-0.01em] ${
              isUnknown ? "text-faint" : "text-ink"
            }`}
          >
            {humanize(property.value)}
          </div>
        </div>
        <ReviewChip required={property.human_review_required} />
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2">
        <ClassificationStatusChip status={property.status} />
        <ConfidenceBadge band={property.confidence_band} />
      </div>

      {property.rationale && (
        <p className="mt-3 text-[12px] leading-relaxed text-muted">{sanitizeModelText(property.rationale)}</p>
      )}

      {property.evidence.length > 0 && (
        <div className="mt-3.5 space-y-2">
          {property.evidence.map((evidence, index) => (
            <div key={index} className="rounded-lg border border-line/80 bg-paper/60 px-3 py-2">
              <p className="text-[11.5px] leading-relaxed text-graphite">
                <span className="mr-1.5 font-bold text-lilac-deep">Evidence</span>
                {sanitizeModelText(evidence.observation)}
              </p>
            </div>
          ))}
        </div>
      )}

      {evidenceImages.length > 0 && (
        <div className="mt-3">
          <ImageStrip analysisId={analysisId} images={evidenceImages} onOpen={onOpenImage} compact />
        </div>
      )}

      {property.missing_information.length > 0 && (
        <div className="mt-3.5 flex items-start gap-2 rounded-lg border border-wheat/50 bg-[#FBF5E9] px-3 py-2">
          <AlertCircle size={13} className="mt-0.5 shrink-0 text-wheat" />
          <div>
            <p className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-[#8a7649]">Missing information</p>
            <ul className="mt-0.5 list-disc space-y-0.5 pl-3.5 text-[11px] leading-relaxed text-[#6b5630]">
              {property.missing_information.map((item, index) => (
                <li key={index}>{sanitizeModelText(item)}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {!property.evidence.length && (
        <div className="mt-3 flex items-center gap-2 rounded-lg border border-dashed border-line px-3 py-2 text-[10.5px] text-faint">
          <ImageOff size={13} />
          No image evidence cited for this label.
        </div>
      )}
    </article>
  );
}

export function StitchCard({
  analysisId,
  stitch,
  images,
  onOpenImage,
}: {
  analysisId: string;
  stitch: import("../types/api").StitchAssessment;
  images: ImageAsset[];
  onOpenImage: (id: string) => void;
}) {
  return (
    <article className="panel p-5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="eyebrow">Stitch construction</div>
          <div className="mt-1.5 font-display text-[23px] font-semibold leading-none">{humanize(stitch.value)}</div>
          <div className="mt-1.5 inline-flex rounded-full border border-line bg-paper px-2 py-0.5 font-mono text-[10px] font-semibold text-muted">
            {stitch.iso_reference}
          </div>
        </div>
        <ReviewChip required={stitch.human_review_required} />
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <ClassificationStatusChip status={stitch.status} />
        <ConfidenceBadge band={stitch.confidence_band} />
      </div>
      {stitch.locations.length > 0 && (
        <p className="mt-2 text-[11px] text-muted">
          <span className="font-bold text-graphite">Locations:</span> {stitch.locations.join(", ")}
        </p>
      )}
      {stitch.rationale && <p className="mt-2 text-[12px] leading-relaxed text-muted">{sanitizeModelText(stitch.rationale)}</p>}
      {stitch.evidence.length > 0 && (
        <div className="mt-3 space-y-2">
          {stitch.evidence.map((evidence, index) => (
            <p key={index} className="rounded-lg border border-line/80 bg-paper/60 px-3 py-2 text-[11.5px] leading-relaxed">
              <span className="mr-1.5 font-bold text-lilac-deep">Evidence</span>
              {sanitizeModelText(evidence.observation)}
            </p>
          ))}
        </div>
      )}
      <div className="mt-3">
        <ImageStrip
          analysisId={analysisId}
          images={images.filter((image) =>
            stitch.evidence.some((evidence) => evidence.image_ids.includes(image.id)),
          )}
          onOpen={onOpenImage}
          compact
        />
      </div>
    </article>
  );
}
