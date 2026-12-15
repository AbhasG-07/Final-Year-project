import { Link } from "react-router-dom";
import {
  Camera,
  CircleAlert,
  Cpu,
  Grid2x2,
  Info,
  Layers,
  Ruler,
  ScanLine,
  Scissors,
  ShieldAlert,
  Sparkles,
  Weight,
} from "lucide-react";
import { useAnalysisContext } from "./AnalysisDetail";
import { PropertyCard, StitchCard } from "../components/PropertyCard";
import { ClassificationStatusChip, ConfidenceBadge, ReviewChip } from "../components/StatusChips";
import { EmptyState, InfoNote, SectionTitle } from "../components/ui";
import { humanize, sanitizeModelText } from "../lib/format";

function SummaryTile({
  icon,
  label,
  value,
  status,
  confidence,
  note,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  status: import("../types/api").ClassificationStatus;
  confidence: import("../types/api").ConfidenceBand;
  note?: string;
}) {
  return (
    <div className="panel p-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 text-[9.5px] font-bold uppercase tracking-[0.13em] text-faint">
          <span className="text-lilac-deep">{icon}</span>
          {label}
        </div>
        <ClassificationStatusChip status={status} />
      </div>
      <div className={`mt-2 font-display text-[24px] font-semibold leading-none ${value === "Unknown" || value === "Not Applicable" ? "text-faint" : "text-ink"}`}>
        {value}
      </div>
      <div className="mt-2.5 flex items-center justify-between gap-2">
        <ConfidenceBadge band={confidence} compact />
        <span className="text-[9.5px] text-faint">{note ?? humanize(confidence)}</span>
      </div>
    </div>
  );
}

export default function ClassificationPage() {
  const { record, openImage } = useAnalysisContext();
  const classification = record.classification;

  if (!classification) {
    return (
      <EmptyState
        icon={<ScanLine size={20} />}
        title="Classification is not available yet"
        description={
          record.status === "failed"
            ? "The visual-classification stage failed. Retry the pipeline from the analysis header."
            : "The hosted model is still working, or this analysis has not been run."
        }
        actionLabel="Open progress"
        actionTo={`/analyses/${record.id}/run`}
      />
    );
  }

  const reviewCount =
    classification.review_flags.length +
    [
      classification.structure,
      classification.weave,
      classification.knit,
      classification.weight,
    ].filter((item) => item.human_review_required).length +
    classification.surface_finishes.filter((item) => item.human_review_required).length +
    classification.stitches.filter((item) => item.human_review_required).length;

  const weaveOrKnit =
    classification.structure.value === "knitted"
      ? { label: "Knit structure", prop: classification.knit }
      : { label: "Weave structure", prop: classification.weave };

  return (
    <div className="fade-in space-y-7">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <SummaryTile
          icon={<Layers size={13} />}
          label="Fabric structure"
          value={humanize(classification.structure.value)}
          status={classification.structure.status}
          confidence={classification.structure.confidence_band}
        />
        <SummaryTile
          icon={<Grid2x2 size={13} />}
          label={weaveOrKnit.label}
          value={humanize(weaveOrKnit.prop.value)}
          status={weaveOrKnit.prop.status}
          confidence={weaveOrKnit.prop.confidence_band}
        />
        <SummaryTile
          icon={<Weight size={13} />}
          label="Fabric weight"
          value={humanize(classification.weight.value)}
          status={classification.weight.status}
          confidence={classification.weight.confidence_band}
          note={classification.measured_gsm ? `${classification.measured_gsm} g/m² measured` : "visual inference"}
        />
        <SummaryTile
          icon={<Scissors size={13} />}
          label="Construction"
          value={
            classification.stitches.length
              ? classification.stitches.map((stitch) => humanize(stitch.value)).join(", ")
              : "Not observed"
          }
          status={classification.stitches.length ? "observed" : "unknown"}
          confidence={classification.stitches.length ? classification.stitches[0].confidence_band : "low"}
          note={`${classification.surface_finishes.length} finish${classification.surface_finishes.length === 1 ? "" : "es"}`}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.55fr_0.75fr]">
        <div className="space-y-4">
          <SectionTitle
            index="01"
            title="Visual classification"
            description="Each property carries its own evidence, status, and review flag. Confidence is an ordinal band, not a calibrated probability."
          />
          <div className="grid gap-3 md:grid-cols-2">
            <PropertyCard analysisId={record.id} property={classification.structure} images={record.images} onOpenImage={openImage} />
            <PropertyCard
              analysisId={record.id}
              property={classification.structure.value === "knitted" ? classification.knit : classification.weave}
              images={record.images}
              onOpenImage={openImage}
            />
            <PropertyCard analysisId={record.id} property={classification.weight} images={record.images} onOpenImage={openImage} />
            <div className="panel flex flex-col p-5">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="eyebrow">Measurement status</div>
                  <div className="mt-1.5 font-display text-[25px] font-semibold leading-none">
                    {classification.measured_gsm ? `${classification.measured_gsm} g/m²` : "No GSM"}
                  </div>
                </div>
                <span className={classification.measured_gsm ? "chip-ok" : "chip-warn"}>
                  {classification.measured_gsm ? "Measured" : "Not measured"}
                </span>
              </div>
              <p className="mt-3 text-[12px] leading-relaxed text-muted">
                {classification.measured_gsm
                  ? "The user-supplied GSM is authoritative and overrides the visual weight impression. The measurement method and sampling location are still unrecorded."
                  : "No measured GSM was supplied. The system will not convert a visual impression into a g/m² number."}
              </p>
              <div className="mt-auto flex items-start gap-2 rounded-lg border border-line bg-paper/60 px-3 py-2 text-[10.5px] leading-relaxed text-faint">
                <Ruler size={13} className="mt-0.5 shrink-0" />
                EPI, PPI, yarn count, and twist are not estimated from photographs.
              </div>
            </div>
          </div>

          <SectionTitle
            index="02"
            title="Surface characteristics"
            description="Finish is a surface treatment, not a fibre identity. Printed patterns are not treated as woven motifs."
          />
          {classification.surface_finishes.length ? (
            <div className="grid gap-3 md:grid-cols-2">
              {classification.surface_finishes.map((finish, index) => (
                <PropertyCard
                  key={`${finish.value}-${index}`}
                  analysisId={record.id}
                  property={finish}
                  images={record.images}
                  onOpenImage={openImage}
                />
              ))}
            </div>
          ) : (
            <InfoNote tone="warm">
              No surface finish was established from the photographs. The report will record this as an evidence
              gap rather than defaulting to “raw”.
            </InfoNote>
          )}

          <SectionTitle
            index="03"
            title="Stitch & construction"
            description="Stitch labels are only emitted from seam-detail images. A full-garment photo cannot resolve stitch formation."
          />
          {classification.stitches.length ? (
            <div className="grid gap-3 md:grid-cols-2">
              {classification.stitches.map((stitch) => (
                <StitchCard
                  key={stitch.value}
                  analysisId={record.id}
                  stitch={stitch}
                  images={record.images}
                  onOpenImage={openImage}
                />
              ))}
            </div>
          ) : (
            <div className="panel flex items-start gap-3 p-5">
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-line bg-paper text-faint">
                <Scissors size={16} />
              </span>
              <div>
                <p className="text-[12.5px] font-bold">Stitch construction not observed</p>
                <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                  No seam-detail image was supplied, or the seam could not be resolved. The rule engine will use a
                  provisional, clearly-labelled default and require human confirmation.
                </p>
                <Link to={`/analyses/${record.id}/recommendations`} className="mt-2 inline-flex text-[11px] font-bold text-lilac-deep">
                  See provisional construction rules →
                </Link>
              </div>
            </div>
          )}

          {classification.construction_observations.length > 0 && (
            <div className="panel p-5">
              <div className="flex items-center gap-2">
                <Camera size={14} className="text-lilac-deep" />
                <h3 className="text-[12px] font-extrabold">Hosted-model construction observations</h3>
              </div>
              <ul className="mt-2.5 space-y-1.5">
                {classification.construction_observations.map((observation, index) => (
                  <li key={index} className="flex items-start gap-2 text-[11.5px] leading-relaxed text-muted">
                    <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-lilac" />
                    {sanitizeModelText(observation)}
                  </li>
                ))}
              </ul>
              <p className="mt-2 text-[10px] text-faint">These are visual prompts for inspection, not verified facts.</p>
            </div>
          )}
        </div>

        <aside className="space-y-4">
          <div className="panel p-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles size={14} className="text-lilac-deep" />
                <h3 className="text-[12px] font-extrabold">Hosted-model summary</h3>
              </div>
              <ConfidenceBadge band={classification.structure.confidence_band} compact />
            </div>
            <p className="mt-2.5 text-[11.5px] leading-relaxed text-graphite">{sanitizeModelText(classification.model_summary)}</p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              <span className="chip-neutral">Hosted multimodal model</span>
              <span className="chip-neutral">prompt {classification.provenance.prompt_version}</span>
              <span className="chip-neutral">schema {classification.provenance.schema_version}</span>
            </div>
          </div>

          <div className={`panel p-5 ${reviewCount > 0 ? "border-rust/25" : ""}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ShieldAlert size={14} className={reviewCount ? "text-rust" : "text-olive"} />
                <h3 className="text-[12px] font-extrabold">Review required</h3>
              </div>
              <span className={reviewCount ? "chip-warn" : "chip-ok"}>{reviewCount}</span>
            </div>
            {reviewCount > 0 ? (
              <ul className="mt-3 space-y-2">
                {classification.review_flags.map((flag, index) => (
                  <li key={index} className="flex items-start gap-2 text-[11px] leading-relaxed text-muted">
                    <CircleAlert size={12} className="mt-0.5 shrink-0 text-rust" />
                    {sanitizeModelText(flag)}
                  </li>
                ))}
                {classification.review_flags.length === 0 && (
                  <li className="text-[11px] text-muted">One or more properties are low-confidence or unresolved.</li>
                )}
              </ul>
            ) : (
              <p className="mt-2 text-[11px] leading-relaxed text-muted">
                No explicit flags were raised. Expert review is still required before production use.
              </p>
            )}
          </div>

          <div className="panel p-5">
            <div className="flex items-center gap-2">
              <Info size={14} className="text-lilac-deep" />
              <h3 className="text-[12px] font-extrabold">Image-set adequacy</h3>
            </div>
            <div className="mt-3 space-y-2">
              {[
                ["Macro fabric", classification.image_quality.macro_coverage],
                ["Seam detail", classification.image_quality.seam_coverage],
                ["Full garment", classification.image_quality.full_garment_coverage],
              ].map(([label, present]) => (
                <div key={String(label)} className="flex items-center justify-between text-[11px]">
                  <span className="text-muted">{String(label)}</span>
                  <ReviewChip required={!present} />
                </div>
              ))}
            </div>
            <div className="mt-3 border-t border-line pt-2.5 text-[10.5px] text-faint">
              Quality: <span className="font-bold text-graphite">{humanize(classification.image_quality.quality)}</span>
              {classification.image_quality.quality_notes.length > 0 && (
                <ul className="mt-1 list-disc space-y-0.5 pl-3.5">
                  {classification.image_quality.quality_notes.map((note, index) => (
                    <li key={index}>{note}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="panel p-5">
            <div className="flex items-center gap-2">
              <Cpu size={14} className="text-lilac-deep" />
              <h3 className="text-[12px] font-extrabold">Provenance</h3>
            </div>
            <dl className="mt-2 space-y-1.5 text-[10.5px]">
              {[
                ["Provider", classification.provenance.is_fixture ? "Demonstration fixture" : classification.provenance.provider ? "Provider configured" : "Not configured"],
                ["Model", "Hosted multimodal model"],
                ["Latency", classification.provenance.latency_ms ? `${(classification.provenance.latency_ms / 1000).toFixed(1)} s` : "—"],
                ["Retries", String(classification.provenance.retries)],
                ["Cost (list)", classification.provenance.usage?.cost_usd ? `$${Number(classification.provenance.usage.cost_usd).toFixed(4)}` : "—"],
              ].map(([label, value]) => (
                <div key={String(label)} className="flex justify-between gap-3">
                  <dt className="text-faint">{String(label)}</dt>
                  <dd className="max-w-[58%] truncate text-right font-semibold text-graphite">{String(value)}</dd>
                </div>
              ))}
            </dl>
            {classification.provenance.is_fixture && (
              <p className="mt-2 rounded-lg bg-rust-soft px-2 py-1.5 text-[10px] font-bold text-rust">
                Fixture response — no model inference.
              </p>
            )}
          </div>

          <div className="panel p-5">
            <div className="eyebrow">Known limitations</div>
            <ul className="mt-2 space-y-1.5">
              {classification.overall_limitations.map((limitation, index) => (
                <li key={index} className="flex items-start gap-2 text-[10.5px] leading-relaxed text-muted">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-wheat" />
                  {sanitizeModelText(limitation)}
                </li>
              ))}
            </ul>
          </div>
        </aside>
      </div>

      <div className="panel flex flex-wrap items-center justify-between gap-3 bg-ink px-5 py-4 text-paper">
        <div>
          <div className="text-[9.5px] font-bold uppercase tracking-[0.16em] text-white/45">Next stage</div>
          <p className="mt-1 text-[13px] font-bold text-white">Apply the deterministic rule engine</p>
        </div>
        <Link to={`/analyses/${record.id}/recommendations`} className="btn-lilac !text-[11.5px]">
          View recommendations <span aria-hidden="true">→</span>
        </Link>
      </div>
    </div>
  );
}
