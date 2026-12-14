import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CircleAlert,
  FileText,
  Image as ImageIcon,
  Info,
  Loader2,
  Play,
  Ruler,
  ScanLine,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { ErrorBanner, InfoNote, SectionTitle } from "../components/ui";
import { PendingImage, UPLOAD_CONFIG, UploadZone } from "../components/UploadZone";
import { api, formatError } from "../services/api";
import { useApp } from "../services/AppContext";
import type { ImageKind, SampleSummary } from "../types/api";
import { classNames, humanize } from "../lib/format";

const KINDS: ImageKind[] = ["full_garment", "macro_fabric", "seam_detail"];

const CATEGORY_OPTIONS = [
  ["shirt", "Shirt / blouse"],
  ["trousers", "Trousers / shorts"],
  ["dress", "Dress"],
  ["outerwear", "Outerwear / jacket"],
  ["knitwear", "Knitwear"],
  ["skirt", "Skirt"],
  ["other", "Other"],
];

interface FormState {
  garmentCategory: string;
  intendedUse: string;
  garmentWeightG: string;
  fabricGsm: string;
  fabricWidthCm: string;
  productionVolumeM: string;
  declaredMaterial: string;
  careLabelText: string;
  notes: string;
}

const EMPTY_FORM: FormState = {
  garmentCategory: "",
  intendedUse: "",
  garmentWeightG: "",
  fabricGsm: "",
  fabricWidthCm: "",
  productionVolumeM: "",
  declaredMaterial: "",
  careLabelText: "",
  notes: "",
};

function StepMarker({ step, current }: { step: number; current: number }) {
  const labels = ["Images", "Context", "Review & run"];
  const complete = step < current;
  const active = step === current;
  return (
    <div className="flex items-center gap-2">
      <span
        className={classNames(
          "grid h-7 w-7 place-items-center rounded-full border text-[10px] font-bold",
          complete
            ? "border-olive/30 bg-olive-soft text-olive"
            : active
              ? "border-lilac bg-lilac-soft text-lilac-deep"
              : "border-line bg-paper text-faint",
        )}
      >
        {complete ? <Check size={13} strokeWidth={3} /> : step}
      </span>
      <span className={classNames("hidden text-[11px] font-bold sm:block", active ? "text-ink" : "text-faint")}>
        {labels[step - 1]}
      </span>
    </div>
  );
}

function numberOrNull(value: string): number | null {
  const cleaned = value.trim();
  if (!cleaned) return null;
  const parsed = Number(cleaned);
  return Number.isFinite(parsed) ? parsed : null;
}

export default function NewAnalysis() {
  const navigate = useNavigate();
  const { config, provider } = useApp();
  const [step, setStep] = useState(1);
  const [images, setImages] = useState<Record<ImageKind, PendingImage[]>>({
    full_garment: [],
    macro_fabric: [],
    seam_detail: [],
  });
  const [form, setForm] = useState<FormState>(EMPTY_FORM);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [samples, setSamples] = useState<SampleSummary[]>([]);
  const [startingSample, setStartingSample] = useState<string | null>(null);

  useEffect(() => {
    api
      .listSamples()
      .then(setSamples)
      .catch(() => setSamples([]));
  }, []);

  const totalImages = KINDS.reduce((sum, kind) => sum + images[kind].length, 0);
  const maxImages = config?.maxImagesPerAnalysis ?? 12;
  const maxBytes = config?.maxImageBytes ?? 15 * 1024 * 1024;
  const providerReady = Boolean(provider?.configured);
  const missing = useMemo(
    () =>
      [
        !form.garmentCategory && "Garment category",
        !form.intendedUse && "Intended use",
        !form.fabricGsm && "Measured fabric GSM",
        !form.fabricWidthCm && "Fabric width",
        !form.productionVolumeM && "Production volume",
        !form.declaredMaterial && "Declared material",
        !form.careLabelText && "Care-label text",
      ].filter(Boolean) as string[],
    [form],
  );

  const addFiles = (kind: ImageKind, files: File[]) => {
    setError(null);
    const room = maxImages - totalImages;
    if (room <= 0) {
      setError(`You can upload at most ${maxImages} images per analysis.`);
      return;
    }
    const accepted: PendingImage[] = [];
    for (const file of files.slice(0, room)) {
      if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
        setError(`${file.name} is not a JPEG, PNG, or WebP image.`);
        continue;
      }
      if (file.size > maxBytes) {
        setError(`${file.name} exceeds the ${(maxBytes / 1024 / 1024).toFixed(0)} MB limit.`);
        continue;
      }
      accepted.push({
        localId: `${kind}-${file.name}-${file.size}-${Math.random().toString(36).slice(2, 8)}`,
        file,
        preview: URL.createObjectURL(file),
        sourceUrl: "",
        attribution: "",
      });
    }
    if (accepted.length) {
      setImages((current) => ({ ...current, [kind]: [...current[kind], ...accepted] }));
    }
  };

  const removeImage = (kind: ImageKind, localId: string) => {
    setImages((current) => {
      const target = current[kind].find((image) => image.localId === localId);
      if (target) URL.revokeObjectURL(target.preview);
      return { ...current, [kind]: current[kind].filter((image) => image.localId !== localId) };
    });
  };

  const updateImageMeta = (
    kind: ImageKind,
    localId: string,
    patch: Partial<Pick<PendingImage, "sourceUrl" | "attribution">>,
  ) => {
    setImages((current) => ({
      ...current,
      [kind]: current[kind].map((image) => (image.localId === localId ? { ...image, ...patch } : image)),
    }));
  };

  const submit = async () => {
    setError(null);
    if (!providerReady) {
      setError("The inference provider is not configured. Add a key in the backend environment before submitting.");
      return;
    }
    if (totalImages === 0) {
      setError("Add at least one image before submitting.");
      setStep(1);
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        garment_category: form.garmentCategory || null,
        intended_use: form.intendedUse || null,
        garment_weight_g: numberOrNull(form.garmentWeightG),
        fabric_gsm: numberOrNull(form.fabricGsm),
        fabric_width_cm: numberOrNull(form.fabricWidthCm),
        production_volume_m: numberOrNull(form.productionVolumeM),
        care_label_text: form.careLabelText || null,
        declared_material: form.declaredMaterial || null,
        notes: form.notes || null,
      };
      const body = new FormData();
      body.append("metadata", JSON.stringify(payload));
      body.append("auto_run", "true");
      const attributions: Record<string, { sourceUrl: string; attribution: string }[]> = {};
      for (const kind of KINDS) {
        for (const image of images[kind]) {
          body.append(kind, image.file, image.file.name);
        }
        attributions[kind] = images[kind].map((image) => ({
          sourceUrl: image.sourceUrl,
          attribution: image.attribution,
        }));
      }
      body.append("attributions", JSON.stringify(attributions));
      const created = await api.createAnalysis(body);
      navigate(`/analyses/${created.id}/run`, { replace: true });
    } catch (err) {
      setError(formatError(err));
      setSubmitting(false);
    }
  };

  const loadSample = async (sample: SampleSummary) => {
    setError(null);
    if (!providerReady) {
      setError("The inference provider is not configured. Add a key in the backend environment before running a sample.");
      return;
    }
    setStartingSample(sample.id);
    try {
      const created = await api.analyseSample(sample.id);
      navigate(`/analyses/${created.id}/run`, { replace: true });
    } catch (err) {
      setError(formatError(err));
      setStartingSample(null);
    }
  };

  const stepValid = step === 1 ? totalImages > 0 : true;
  const goNext = () => {
    setError(null);
    if (!stepValid) {
      setError("Add at least one image to continue. A macro close-up is strongly recommended.");
      return;
    }
    if (step < 3) setStep(step + 1);
    else void submit();
  };

  return (
    <div className="shell py-8 lg:py-10">
      <PageHeader
        back={{ to: "/", label: "Dashboard" }}
        eyebrow="New garment analysis"
        title="Build a structured sample record"
        description="Upload what you have. Missing categories are allowed and are reported as evidence gaps, not filled with guesses."
        actions={
          <div className="flex items-center gap-4 rounded-full border border-line bg-surface px-4 py-2 shadow-card">
            {[1, 2, 3].map((number) => (
              <StepMarker key={number} step={number} current={step} />
            ))}
          </div>
        }
      />

      {error && <div className="mb-5"><ErrorBanner message={error} /></div>}
      {!providerReady && config && (
        <div className="mb-5">
          <InfoNote tone="warm">
            <strong>Inference is not configured.</strong> You can prepare the sample, but cannot run it until a
            provider key is present. <Link to="/system" className="font-bold underline">Open setup</Link>
          </InfoNote>
        </div>
      )}

      <div className="mb-5 h-1.5 overflow-hidden rounded-full bg-line/70">
        <div
          className="h-full rounded-full bg-lilac-deep transition-all duration-500"
          style={{ width: `${(step / 3) * 100}%` }}
        />
      </div>

      {step === 1 && (
        <div className="fade-up grid gap-4 lg:grid-cols-[1.35fr_0.65fr]">
          <div className="space-y-4">
            {samples.length > 0 && (
              <section className="panel overflow-hidden border-lilac/30 bg-lilac-mist/50">
                <div className="flex flex-wrap items-start justify-between gap-3 px-4 py-3.5">
                  <div>
                    <div className="flex items-center gap-2">
                      <Sparkles size={14} className="text-lilac-deep" />
                      <h3 className="text-[12.5px] font-extrabold">Try a demonstration sample</h3>
                      <span className="chip-lilac !py-0.5">attribution preserved</span>
                    </div>
                    <p className="mt-1 max-w-2xl text-[11px] leading-relaxed text-muted">
                      Six Wikimedia Commons frames of a denim jacket: full garment, twill macro, selvedge, and
                      overlock seam details. It runs through the live model exactly like an upload.
                    </p>
                  </div>
                </div>
                {samples.map((sample) => (
                  <div key={sample.id} className="flex flex-wrap items-center gap-3 border-t border-lilac/15 px-4 py-3">
                    <div className="min-w-0 flex-1">
                      <p className="text-[11.5px] font-bold text-ink">{sample.name}</p>
                      <p className="mt-0.5 text-[10px] text-faint">
                        {sample.image_count} images · {sample.attribution.slice(0, 2).join(" · ")}
                        {sample.attribution.length > 2 ? " · …" : ""}
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn-secondary !text-[10.5px]"
                      onClick={() => void loadSample(sample)}
                      disabled={Boolean(startingSample) || !providerReady}
                    >
                      {startingSample === sample.id ? <Loader2 size={12} className="animate-spin" /> : <Play size={12} />}
                      {startingSample === sample.id ? "Starting…" : "Run sample"}
                    </button>
                  </div>
                ))}
              </section>
            )}
            {KINDS.map((kind) => {
              const meta = UPLOAD_CONFIG[kind];
              return (
                <UploadZone
                  key={kind}
                  kind={kind}
                  title={meta.title}
                  description={meta.description}
                  guidance={meta.guidance}
                  recommended={meta.recommended}
                  images={images[kind]}
                  maxRemaining={maxImages - totalImages}
                  onFiles={(files) => addFiles(kind, files)}
                  onRemove={(localId) => removeImage(kind, localId)}
                  onMetaChange={(localId, patch) => updateImageMeta(kind, localId, patch)}
                />
              );
            })}
          </div>

          <aside className="space-y-4">
            <div className="panel p-5">
              <div className="eyebrow">Capture discipline</div>
              <h3 className="display mt-1.5 text-[19px]">What makes a usable sample</h3>
              <div className="mt-3 space-y-3">
                {[
                  ["Lighting", "Diffused, daylight-balanced; avoid mixed colour temperatures and direct flash."],
                  ["Scale", "A ruler or coin in one macro frame helps a human reviewer judge yarn size."],
                  ["Focus", "The yarn path must be resolvable. Blur and glare are flagged, not guessed through."],
                  ["Coverage", "Full garment + at least two macro angles + inside-out seams is the strong set."],
                ].map(([label, body]) => (
                  <div key={label}>
                    <p className="text-[10px] font-bold uppercase tracking-[0.12em] text-lilac-deep">{label}</p>
                    <p className="mt-0.5 text-[11px] leading-relaxed text-muted">{body}</p>
                  </div>
                ))}
              </div>
            </div>
            <div className="panel p-5">
              <div className="flex items-center gap-2 text-[12px] font-extrabold">
                <ImageIcon size={15} className="text-lilac-deep" />
                {totalImages} / {maxImages} images
              </div>
              <div className="mt-3 space-y-2">
                {KINDS.map((kind) => (
                  <div key={kind} className="flex items-center justify-between text-[11px]">
                    <span className="text-muted">{humanize(kind)}</span>
                    <span className="font-bold text-graphite">{images[kind].length}</span>
                  </div>
                ))}
              </div>
              <div className="mt-3 rounded-lg border border-lilac/20 bg-lilac-mist px-3 py-2 text-[10.5px] leading-relaxed text-lilac-deep">
                <strong>Recommended set:</strong> 7 images — 1 full garment, 3 macro close-ups, 3 seam details.
                The app runs with 1 image but will mark unsupported properties as unknown.
              </div>
              {!images.macro_fabric.length && (
                <div className="mt-2 flex items-start gap-2 rounded-lg border border-wheat/50 bg-[#FBF5E9] px-3 py-2 text-[10.5px] leading-relaxed text-[#6b5630]">
                  <CircleAlert size={13} className="mt-0.5 shrink-0" />
                  Without a macro close-up, weave and knit structure will be returned as unknown.
                </div>
              )}
            </div>
            <InfoNote>
              <span className="flex items-start gap-2">
                <Sparkles size={13} className="mt-0.5 shrink-0" />
                Images are sent to the configured hosted provider for inference. Do not upload confidential
                client material without authorization.
              </span>
            </InfoNote>
          </aside>
        </div>
      )}

      {step === 2 && (
        <div className="fade-up grid gap-4 lg:grid-cols-[1.35fr_0.65fr]">
          <div className="panel p-6">
            <SectionTitle
              title="Sample context"
              description="All fields are optional. Measured values are treated differently from visual inferences."
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="label" htmlFor="category">Garment category</label>
                <select
                  id="category"
                  className="input"
                  value={form.garmentCategory}
                  onChange={(event) => setForm({ ...form, garmentCategory: event.target.value })}
                >
                  <option value="">Not specified</option>
                  {CATEGORY_OPTIONS.map(([value, label]) => (
                    <option key={value} value={value}>{label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label" htmlFor="use">Intended use</label>
                <input
                  id="use"
                  className="input"
                  placeholder="e.g. formal shirting, activewear"
                  value={form.intendedUse}
                  onChange={(event) => setForm({ ...form, intendedUse: event.target.value })}
                />
              </div>
              <div>
                <label className="label" htmlFor="gsm">Measured fabric GSM</label>
                <div className="relative">
                  <input
                    id="gsm"
                    className="input pr-14"
                    type="number"
                    min="1"
                    max="5000"
                    step="0.1"
                    placeholder="e.g. 210"
                    value={form.fabricGsm}
                    onChange={(event) => setForm({ ...form, fabricGsm: event.target.value })}
                  />
                  <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-faint">g/m²</span>
                </div>
                <p className="hint">Measured on a cutter or GSM tester. This is authoritative.</p>
              </div>
              <div>
                <label className="label" htmlFor="weight">Garment weight</label>
                <div className="relative">
                  <input
                    id="weight"
                    className="input pr-10"
                    type="number"
                    min="0"
                    step="0.1"
                    placeholder="e.g. 320"
                    value={form.garmentWeightG}
                    onChange={(event) => setForm({ ...form, garmentWeightG: event.target.value })}
                  />
                  <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-faint">g</span>
                </div>
              </div>
              <div>
                <label className="label" htmlFor="width">Fabric width</label>
                <div className="relative">
                  <input
                    id="width"
                    className="input pr-12"
                    type="number"
                    min="1"
                    step="0.1"
                    placeholder="e.g. 150"
                    value={form.fabricWidthCm}
                    onChange={(event) => setForm({ ...form, fabricWidthCm: event.target.value })}
                  />
                  <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-faint">cm</span>
                </div>
              </div>
              <div>
                <label className="label" htmlFor="volume">Production volume</label>
                <div className="relative">
                  <input
                    id="volume"
                    className="input pr-8"
                    type="number"
                    min="0"
                    step="1"
                    placeholder="e.g. 5000"
                    value={form.productionVolumeM}
                    onChange={(event) => setForm({ ...form, productionVolumeM: event.target.value })}
                  />
                  <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[10px] font-bold text-faint">m</span>
                </div>
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="material">Declared material (care label)</label>
                <input
                  id="material"
                  className="input"
                  placeholder="e.g. 100% cotton, 60/40 cotton–polyester"
                  value={form.declaredMaterial}
                  onChange={(event) => setForm({ ...form, declaredMaterial: event.target.value })}
                />
                <p className="hint">
                  Recorded as a declaration, not a verified identification. It gates fibre-dependent rules but is
                  never presented as measured composition.
                </p>
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="care">Care-label text</label>
                <textarea
                  id="care"
                  className="input min-h-[70px] resize-y"
                  placeholder="Full care and composition text, if available"
                  value={form.careLabelText}
                  onChange={(event) => setForm({ ...form, careLabelText: event.target.value })}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label" htmlFor="notes">Inspector notes</label>
                <textarea
                  id="notes"
                  className="input min-h-[70px] resize-y"
                  placeholder="Anything the photographs do not show: sample origin, known faults, target hand-feel…"
                  value={form.notes}
                  onChange={(event) => setForm({ ...form, notes: event.target.value })}
                />
              </div>
            </div>
          </div>
          <aside className="space-y-4">
            <div className="panel p-5">
              <div className="flex items-center gap-2">
                <Ruler size={15} className="text-lilac-deep" />
                <h3 className="text-[12px] font-extrabold">Measured vs inferred</h3>
              </div>
              <p className="mt-2 text-[11px] leading-relaxed text-muted">
                A measured GSM overrides the visual weight class and is marked <strong>measured</strong> in the
                report. A garment weight is context, not a fabric GSM. Everything else stays inferred.
              </p>
            </div>
            <div className="panel p-5">
              <div className="flex items-center gap-2">
                <ShieldCheck size={15} className="text-olive" />
                <h3 className="text-[12px] font-extrabold">Fibre stays unknown</h3>
              </div>
              <p className="mt-2 text-[11px] leading-relaxed text-muted">
                NIR, microscopy, and polarised imaging are deliberately not implemented. The rule engine marks
                mercerisation, heat-setting, and dye routes as conditional until a fibre is confirmed.
              </p>
            </div>
            <InfoNote>
              <span className="flex items-start gap-2">
                <Info size={13} className="mt-0.5 shrink-0" />
                Photos of a care label are not analysed as text. Type the declaration if you want it used.
              </span>
            </InfoNote>
          </aside>
        </div>
      )}

      {step === 3 && (
        <div className="fade-up grid gap-4 lg:grid-cols-[1.35fr_0.65fr]">
          <div className="space-y-4">
            <div className="panel p-5">
              <SectionTitle title="Image set" description="These are the exact frames that will be sent to the classifier." />
              <div className="space-y-4">
                {KINDS.map((kind) => (
                  <div key={kind}>
                    <div className="mb-2 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <h4 className="text-[11.5px] font-bold">{humanize(kind)}</h4>
                        <span className="chip-neutral !py-0.5">{images[kind].length}</span>
                      </div>
                      {!images[kind].length && (
                        <span className="text-[10px] font-semibold text-wheat">Not supplied</span>
                      )}
                    </div>
                    {images[kind].length ? (
                      <div className="flex flex-wrap gap-2">
                        {images[kind].map((image) => (
                          <div key={image.localId} className="w-24">
                            <img
                              src={image.preview}
                              alt={image.file.name}
                              className="h-20 w-24 rounded-lg border border-line object-cover"
                            />
                            <p className="mt-1 truncate text-[9px] text-faint">{image.file.name}</p>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <div className="rounded-lg border border-dashed border-line px-3 py-3 text-[10.5px] text-faint">
                        No {humanize(kind).toLowerCase()} supplied — the classifier will flag this gap.
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="panel p-5">
              <SectionTitle title="Sample context" description="Optional fields left blank are reported as missing information." />
              <dl className="grid gap-x-8 sm:grid-cols-2">
                {[
                  ["Garment category", form.garmentCategory ? humanize(form.garmentCategory) : "Not supplied"],
                  ["Intended use", form.intendedUse || "Not supplied"],
                  ["Measured GSM", form.fabricGsm ? `${form.fabricGsm} g/m²` : "Not supplied"],
                  ["Garment weight", form.garmentWeightG ? `${form.garmentWeightG} g` : "Not supplied"],
                  ["Fabric width", form.fabricWidthCm ? `${form.fabricWidthCm} cm` : "Not supplied"],
                  ["Production volume", form.productionVolumeM ? `${form.productionVolumeM} m` : "Not supplied"],
                  ["Declared material", form.declaredMaterial || "Not supplied"],
                  ["Care label", form.careLabelText || "Not supplied"],
                ].map(([label, value]) => (
                  <div key={label} className="border-b border-line/70 py-2.5">
                    <dt className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-faint">{label}</dt>
                    <dd className="mt-0.5 text-[11.5px] font-medium text-graphite">{value}</dd>
                  </div>
                ))}
              </dl>
              {form.notes && <p className="mt-3 rounded-lg bg-paper px-3 py-2 text-[11px] leading-relaxed text-muted">{form.notes}</p>}
            </div>

            {missing.length > 0 && (
              <InfoNote tone="warm">
                <strong>{missing.length} optional field{missing.length === 1 ? "" : "s"} left blank.</strong>{" "}
                The report will list these as missing information and may withhold fibre-dependent recommendations.
              </InfoNote>
            )}
          </div>

          <aside className="space-y-4">
            <div className="panel p-5">
              <div className="eyebrow">What happens next</div>
              <div className="mt-3 space-y-3">
                {[
                  [ScanLine, "Vision classification", "Hosted multimodal model, evidence-linked, retried if JSON is malformed."],
                  [FileText, "Deterministic rules", "Four modules map validated labels to machine and process recommendations."],
                  [ShieldCheck, "Report generation", "Fixed template; LLM prose cannot override rule output."],
                ].map(([Icon, title, body]) => {
                  const Component = Icon as typeof ScanLine;
                  return (
                    <div key={String(title)} className="flex gap-2.5">
                      <span className="mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-md border border-line bg-paper text-lilac-deep">
                        <Component size={13} />
                      </span>
                      <div>
                        <p className="text-[11.5px] font-bold">{String(title)}</p>
                        <p className="mt-0.5 text-[10.5px] leading-relaxed text-muted">{String(body)}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
            <div className="panel bg-ink p-5 text-paper">
              <div className="eyebrow !text-white/45">Ready to run</div>
              <p className="mt-2 font-display text-[19px] leading-snug text-white">
                {totalImages} image{totalImages === 1 ? "" : "s"} · {form.fabricGsm ? `${form.fabricGsm} g/m² measured` : "no measured GSM"}
              </p>
              <p className="mt-2 text-[10.5px] leading-relaxed text-white/60">
                A real hosted-model call will be made. This can take 10–60 seconds depending on the model and image count.
              </p>
              <button type="button" className="btn-lilac mt-4 w-full" onClick={submit} disabled={submitting || !providerReady}>
                {submitting ? <Loader2 size={15} className="animate-spin" /> : <Play size={15} />}
                {submitting ? "Creating analysis…" : "Run analysis"}
              </button>
              {!providerReady && (
                <p className="mt-2 text-[10px] text-wheat">Configure an inference key first.</p>
              )}
            </div>
          </aside>
        </div>
      )}

      <div className="mt-6 flex items-center justify-between border-t border-line pt-4">
        <button
          type="button"
          className="btn-ghost"
          onClick={() => (step === 1 ? navigate("/") : setStep(step - 1))}
          disabled={submitting}
        >
          <ArrowLeft size={14} /> {step === 1 ? "Cancel" : "Back"}
        </button>
        <div className="flex items-center gap-2">
          <span className="text-[10.5px] text-faint">Step {step} of 3</span>
          {step < 3 ? (
            <button type="button" className="btn-primary" onClick={goNext}>
              Continue <ArrowRight size={14} />
            </button>
          ) : (
            <button type="button" className="btn-primary" onClick={submit} disabled={submitting || !providerReady}>
              {submitting ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />}
              {submitting ? "Submitting…" : "Run analysis"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
