import { Download, FileJson, Image as ImageIcon, Info, Layers, Link2, Ruler, ShieldCheck, Timer } from "lucide-react";
import { useAnalysisContext } from "./AnalysisDetail";
import { SectionTitle } from "../components/ui";
import { StageTimeline } from "../components/StageTimeline";
import { api } from "../services/api";
import { formatDate, humanize } from "../lib/format";
import type { ImageKind } from "../types/api";

const KIND_ORDER: ImageKind[] = ["full_garment", "macro_fabric", "seam_detail"];

export default function OverviewPage() {
  const { record, openImage } = useAnalysisContext();
  const metadata = record.metadata;
  const missing = [
    !metadata.garment_category && "Garment category",
    !metadata.intended_use && "Intended use",
    metadata.fabric_gsm == null && "Measured fabric GSM",
    metadata.fabric_width_cm == null && "Fabric width",
    metadata.production_volume_m == null && "Production volume",
    !metadata.declared_material && "Declared material",
    !metadata.care_label_text && "Care-label text",
  ].filter(Boolean) as string[];

  return (
    <div className="fade-in grid gap-5 lg:grid-cols-[1.4fr_0.7fr]">
      <div className="space-y-5">
        <section className="panel p-5">
          <SectionTitle
            title="Image evidence"
            description="The exact frames sent to the hosted classifier. Click any frame to inspect it at full size."
            right={<span className="chip-neutral">{record.images.length} images</span>}
          />
          <div className="space-y-5">
            {KIND_ORDER.map((kind) => {
              const files = record.images.filter((image) => image.kind === kind);
              return (
                <div key={kind}>
                  <div className="mb-2 flex items-center gap-2">
                    <h3 className="text-[11.5px] font-extrabold">{humanize(kind)}</h3>
                    <span className="chip-neutral !py-0.5">{files.length}</span>
                    {!files.length && <span className="text-[10px] font-semibold text-wheat">Not supplied</span>}
                  </div>
                  {files.length ? (
                    <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-4">
                      {files.map((image) => (
                        <button
                          key={image.id}
                          type="button"
                          className="group overflow-hidden rounded-xl border border-line bg-surface text-left"
                          onClick={() => openImage(image.id)}
                        >
                          <img
                            src={api.imageUrl(record.id, image.id, true)}
                            alt={image.filename}
                            className="aspect-[4/3] w-full object-cover transition group-hover:scale-[1.02]"
                          />
                          <div className="px-2 py-1.5">
                            <p className="truncate text-[9.5px] font-bold text-graphite">{image.filename}</p>
                            <p className="text-[8.5px] text-faint">
                              {image.width}×{image.height} · {(image.size_bytes / 1024).toFixed(0)} KB
                            </p>
                            {(image.attribution || image.source_url) && (
                              <p className="mt-0.5 flex items-center gap-1 truncate text-[8.5px] text-lilac-deep">
                                <Link2 size={9} /> {image.attribution || image.source_url}
                              </p>
                            )}
                          </div>
                        </button>
                      ))}
                    </div>
                  ) : (
                    <div className="flex items-center gap-2 rounded-lg border border-dashed border-line px-3 py-4 text-[10.5px] text-faint">
                      <ImageIcon size={14} /> No {humanize(kind).toLowerCase()} in this sample.
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        <section className="panel p-5">
          <SectionTitle title="Pipeline record" description="Persisted stage state and timings for this sample." />
          <StageTimeline stages={record.stages} />
          <div className="mt-3 grid gap-2 sm:grid-cols-3">
            {[
              ["Created", formatDate(record.created_at)],
              ["Updated", formatDate(record.updated_at)],
              ["Inference", record.is_fixture ? "Demonstration fixture" : "Hosted multimodal model"],
            ].map(([label, value]) => (
              <div key={label} className="rounded-lg border border-line bg-paper/60 px-3 py-2">
                <div className="text-[9px] font-bold uppercase tracking-[0.12em] text-faint">{label}</div>
                <div className="mt-0.5 truncate text-[10.5px] font-semibold text-graphite">{value}</div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <aside className="space-y-4">
        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <Layers size={14} className="text-lilac-deep" />
            <h3 className="text-[12px] font-extrabold">Sample metadata</h3>
          </div>
          <dl className="mt-2">
            {[
              ["Garment category", metadata.garment_category ? humanize(metadata.garment_category) : null],
              ["Intended use", metadata.intended_use],
              ["Measured GSM", metadata.fabric_gsm ? `${metadata.fabric_gsm} g/m²` : null],
              ["Garment weight", metadata.garment_weight_g ? `${metadata.garment_weight_g} g` : null],
              ["Fabric width", metadata.fabric_width_cm ? `${metadata.fabric_width_cm} cm` : null],
              ["Production volume", metadata.production_volume_m ? `${metadata.production_volume_m} m` : null],
              ["Declared material", metadata.declared_material],
              ["Care label", metadata.care_label_text],
            ].map(([label, value]) => (
              <div key={String(label)} className="flex justify-between gap-3 border-b border-line/70 py-2 last:border-0">
                <dt className="text-[10px] font-bold uppercase tracking-[0.08em] text-faint">{label}</dt>
                <dd className="max-w-[55%] text-right text-[10.5px] font-semibold text-graphite">{value || "—"}</dd>
              </div>
            ))}
          </dl>
          {metadata.notes && (
            <div className="mt-3 rounded-lg bg-paper px-3 py-2 text-[10.5px] leading-relaxed text-muted">
              <span className="font-bold">Notes:</span> {metadata.notes}
            </div>
          )}
        </section>

        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <Ruler size={14} className="text-wheat" />
            <h3 className="text-[12px] font-extrabold">Missing context</h3>
          </div>
          {missing.length ? (
            <ul className="mt-2 space-y-1.5">
              {missing.map((item) => (
                <li key={item} className="flex items-start gap-2 text-[10.5px] text-muted">
                  <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-wheat" /> {item}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-[10.5px] text-olive">No optional metadata fields are blank.</p>
          )}
        </section>

        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <ShieldCheck size={14} className="text-olive" />
            <h3 className="text-[12px] font-extrabold">Exports</h3>
          </div>
          <p className="mt-1.5 text-[10.5px] leading-relaxed text-muted">
            The JSON export contains the classified properties, image provenance, rule inputs, all rule traces,
            and the report document.
          </p>
          <div className="mt-3 flex flex-col gap-2">
            <a href={api.jsonUrl(record.id)} className="btn-secondary !justify-start !text-[10.5px]" download>
              <FileJson size={12} /> Structured JSON
            </a>
            <a href={api.pdfUrl(record.id)} className="btn-secondary !justify-start !text-[10.5px]" download>
              <Download size={12} /> Specification PDF
            </a>
          </div>
        </section>

        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <Timer size={14} className="text-lilac-deep" />
            <h3 className="text-[12px] font-extrabold">Provenance</h3>
          </div>
          <dl className="mt-2 space-y-1.5 text-[10.5px]">
            <div className="flex justify-between gap-3">
              <dt className="text-faint">Provider</dt>
              <dd className="font-semibold text-graphite">
                {record.is_fixture ? "Demonstration fixture" : record.provider ? "Provider configured" : "Not configured"}
              </dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-faint">Model</dt>
              <dd className="max-w-[55%] truncate text-right font-semibold text-graphite">Hosted multimodal model</dd>
            </div>
            <div className="flex justify-between gap-3">
              <dt className="text-faint">Analysis ID</dt>
              <dd className="max-w-[60%] truncate text-right font-mono text-[9px] text-graphite">{record.id}</dd>
            </div>
          </dl>
          {record.classification && (
            <p className="mt-3 flex items-start gap-2 rounded-lg border border-line bg-paper/60 px-3 py-2 text-[10px] leading-relaxed text-faint">
              <Info size={12} className="mt-0.5 shrink-0" />
              Schema {record.classification.schema_version} · prompt {record.classification.provenance.prompt_version} ·
              evaluated {formatDate(record.classification.provenance.evaluated_at)}
            </p>
          )}
        </section>
      </aside>
    </div>
  );
}
