import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BookOpenCheck,
  Boxes,
  CircleAlert,
  Cpu,
  FileText,
  Image as ImageIcon,
  Layers,
  Plus,
  ScanLine,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { EmptyState, ErrorBanner, InfoNote, LoadingPanel, SectionTitle } from "../components/ui";
import { AnalysisStatusChip } from "../components/StatusChips";
import { api, formatError } from "../services/api";
import { useApp } from "../services/AppContext";
import type { AnalysisSummary, Stats } from "../types/api";
import { formatRelative, humanize } from "../lib/format";

const STAGES = [
  {
    icon: ScanLine,
    number: "01",
    title: "Visual classification",
    body: "A hosted multimodal model inspects full-garment, macro, and seam photographs. It returns a versioned, validated classification and cites the image evidence.",
    tag: "Hosted VLM · zero-shot",
  },
  {
    icon: Boxes,
    number: "02",
    title: "Deterministic rules",
    body: "Four engineering modules select a machine class, yarn route, finishing chain, and construction plan. Every recommendation carries a rule ID and rationale.",
    tag: "No LLM authority",
  },
  {
    icon: FileText,
    number: "03",
    title: "Specification report",
    body: "A fixed 15-section manufacturing specification is populated programmatically. Download a PDF or the full structured JSON with rule traces.",
    tag: "PDF · JSON",
  },
];

export default function Dashboard() {
  const { config, provider } = useApp();
  const [stats, setStats] = useState<Stats | null>(null);
  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const [nextStats, nextAnalyses] = await Promise.all([api.getStats(), api.listAnalyses(6)]);
      setStats(nextStats);
      setAnalyses(nextAnalyses);
    } catch (err) {
      setError(formatError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  return (
    <div className="shell py-8 lg:py-10">
      <div className="mb-8 grid gap-5 xl:grid-cols-[1.5fr_0.9fr]">
        <section className="relative overflow-hidden rounded-2xl border border-line bg-surface p-7 shadow-card sm:p-9">
          <div className="textile-grid pointer-events-none absolute -right-16 -top-20 h-72 w-72 rotate-6 opacity-70" />
          <div className="relative">
            <div className="eyebrow flex items-center gap-2">
              <span className="inline-block h-1.5 w-1.5 rounded-full bg-lilac" />
              Textile manufacturing intelligence
            </div>
            <h1 className="display mt-4 max-w-[19ch] text-[38px] leading-[1.02] sm:text-[50px]">
              From garment photograph to production specification.
            </h1>
            <p className="mt-4 max-w-xl text-[13.5px] leading-relaxed text-muted">
              FabricSpec reads a structured image set, classifies visually observable fabric and
              construction properties, then routes them through a deterministic textile rule engine.
              The output is a traceable draft specification — with uncertainty shown, not hidden.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-2.5">
              <Link to="/analyses/new" className="btn-lilac">
                <Plus size={15} /> New garment analysis
              </Link>
              <Link to="/history" className="btn-secondary">
                Browse analyses <ArrowRight size={14} />
              </Link>
            </div>
            <div className="mt-7 flex flex-wrap items-center gap-x-5 gap-y-2 text-[10.5px] font-semibold uppercase tracking-[0.12em] text-faint">
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck size={13} className="text-olive" /> No fibre guessing
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Cpu size={13} className="text-lilac-deep" /> Hosted multimodal model
              </span>
              <span className="inline-flex items-center gap-1.5">
                <BookOpenCheck size={13} className="text-lilac-deep" /> {config?.ruleCount ?? "—"} declared rules
              </span>
            </div>
          </div>
        </section>

        <section className="panel relative overflow-hidden p-6">
          <div className="flex items-center justify-between">
            <div>
              <div className="eyebrow">Specimen logic</div>
              <h2 className="display mt-1.5 text-[20px]">Two authorities, kept separate</h2>
            </div>
            <Layers size={18} className="text-lilac" />
          </div>
          <div className="mt-5 space-y-3">
            <div className="rounded-xl border border-line bg-paper/60 p-3.5">
              <div className="flex items-center gap-2">
                <span className="grid h-6 w-6 place-items-center rounded-md bg-lilac-soft text-[10px] font-bold text-lilac-deep">
                  V
                </span>
                <p className="text-[11.5px] font-bold">Vision model</p>
                <span className="ml-auto chip-neutral">observes</span>
              </div>
              <p className="mt-1.5 text-[11px] leading-relaxed text-muted">
                Structure, weave or knit, surface finish, visible weight class, and stitch type — each with evidence.
              </p>
            </div>
            <div className="rounded-xl border border-line bg-paper/60 p-3.5">
              <div className="flex items-center gap-2">
                <span className="grid h-6 w-6 place-items-center rounded-md bg-ink text-[10px] font-bold text-paper">
                  R
                </span>
                <p className="text-[11.5px] font-bold">Rule engine</p>
                <span className="ml-auto chip-ok">decides</span>
              </div>
              <p className="mt-1.5 text-[11px] leading-relaxed text-muted">
                Machine class, yarn preparation, finishing, stitching. The report writer cannot overrule it.
              </p>
            </div>
          </div>
          <div className="mt-4 flex items-start gap-2 rounded-lg bg-lilac-mist px-3 py-2.5 text-[10.5px] leading-relaxed text-lilac-deep">
            <Sparkles size={13} className="mt-0.5 shrink-0" />
            Prompted classification is not fine-tuning, and this interface will always say so.
          </div>
        </section>
      </div>

      {error && <div className="mb-6"><ErrorBanner message={error} onRetry={load} /></div>}
      {!provider?.configured && (
        <div className="mb-6">
          <InfoNote tone="warm">
            <strong>No inference provider is configured.</strong> The application will not create placeholder
            predictions. Add a hosted inference provider key to the backend environment and restart the backend.
            <Link to="/system" className="ml-2 font-bold underline">Open system setup</Link>
          </InfoNote>
        </div>
      )}

      <div className="mb-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[
          { label: "Total analyses", value: stats?.total ?? 0, hint: "Stored on this workstation" },
          { label: "Completed", value: stats?.complete ?? 0, hint: "Classification + rules + report" },
          { label: "Images inspected", value: stats?.images ?? 0, hint: "Garment, macro, and seam frames" },
          {
            label: "Provider",
            value: provider?.configured ? (provider.fixture_mode ? "Fixture" : "Live") : "Offline",
            hint: provider?.fixture_mode ? "Fixture mode" : provider?.configured ? "Provider configured" : "Not configured",
          },
        ].map((metric) => (
          <div key={metric.label} className="panel px-5 py-4">
            <div className="eyebrow">{metric.label}</div>
            <div className="mt-1.5 font-display text-[27px] font-semibold leading-none">{metric.value}</div>
            <div className="mt-1.5 truncate text-[10.5px] text-faint">{metric.hint}</div>
          </div>
        ))}
      </div>

      <section className="mb-8">
        <SectionTitle
          title="Recent analyses"
          description="Open a previous sample to inspect its evidence, rule traces, and report."
          right={
            analyses.length > 0 ? (
              <Link to="/history" className="btn-ghost !text-[11px]">
                View all <ArrowRight size={13} />
              </Link>
            ) : undefined
          }
        />
        {loading ? (
          <LoadingPanel label="Loading analyses…" />
        ) : analyses.length === 0 ? (
          <EmptyState
            icon={<ImageIcon size={20} />}
            title="No garment has been analysed yet"
            description="Start with one macro close-up, or upload the full three-category set for a stronger specification."
            actionLabel="Create the first analysis"
            actionTo="/analyses/new"
          />
        ) : (
          <div className="panel overflow-hidden">
            <div className="hidden grid-cols-[1.8fr_0.8fr_0.8fr_0.8fr_0.7fr_auto] gap-3 border-b border-line bg-paper/60 px-4 py-2.5 text-[9.5px] font-bold uppercase tracking-[0.13em] text-faint md:grid">
              <span>Sample</span>
              <span>Structure</span>
              <span>Weave / knit</span>
              <span>Weight</span>
              <span>Status</span>
              <span />
            </div>
            {analyses.map((analysis) => (
              <Link
                key={analysis.id}
                to={`/analyses/${analysis.id}/classification`}
                className="grid grid-cols-[auto_1fr_auto] items-center gap-3 border-b border-line/70 px-4 py-3 no-underline transition last:border-0 hover:bg-lilac-mist/50 md:grid-cols-[1.8fr_0.8fr_0.8fr_0.8fr_0.7fr_auto]"
              >
                <div className="flex min-w-0 items-center gap-3">
                  {analysis.thumbnail_url ? (
                    <img
                      src={analysis.thumbnail_url}
                      alt=""
                      className="h-10 w-12 rounded-md border border-line object-cover"
                    />
                  ) : (
                    <span className="grid h-10 w-12 place-items-center rounded-md border border-line bg-paper text-faint">
                      <ImageIcon size={15} />
                    </span>
                  )}
                  <span className="min-w-0">
                    <span className="block truncate text-[12px] font-bold text-ink">{analysis.title}</span>
                    <span className="mt-0.5 block text-[10px] text-faint">
                      {formatRelative(analysis.created_at)} · {analysis.image_count} images
                      {analysis.is_fixture ? " · fixture" : ""}
                    </span>
                  </span>
                </div>
                <span className="hidden text-[11.5px] font-medium text-graphite md:block">
                  {humanize(analysis.structure)}
                </span>
                <span className="hidden text-[11.5px] text-muted md:block">{humanize(analysis.weave)}</span>
                <span className="hidden text-[11.5px] text-muted md:block">{humanize(analysis.weight)}</span>
                <span className="hidden md:block">
                  <AnalysisStatusChip status={analysis.status} />
                </span>
                <span className="flex items-center gap-2">
                  {analysis.review_flags > 0 && (
                    <span className="chip-warn !px-2 !py-0.5" title={`${analysis.review_flags} review flags`}>
                      <TriangleAlert size={10} /> {analysis.review_flags}
                    </span>
                  )}
                  <ArrowRight size={14} className="text-faint" />
                </span>
              </Link>
            ))}
          </div>
        )}
      </section>

      <section className="mb-8">
        <SectionTitle
          title="How a specification is built"
          description="The paper's three-stage architecture, implemented with a hosted multimodal classifier in place of the originally planned fine-tuned VLM."
        />
        <div className="grid gap-3 lg:grid-cols-3">
          {STAGES.map((stage) => {
            const Icon = stage.icon;
            return (
              <article key={stage.number} className="panel relative overflow-hidden p-5">
                <span className="absolute right-4 top-3 font-display text-[42px] font-semibold leading-none text-line/70">
                  {stage.number}
                </span>
                <span className="grid h-9 w-9 place-items-center rounded-lg border border-lilac/20 bg-lilac-soft text-lilac-deep">
                  <Icon size={17} />
                </span>
                <h3 className="mt-4 text-[14px] font-extrabold">{stage.title}</h3>
                <p className="mt-1.5 text-[11.5px] leading-relaxed text-muted">{stage.body}</p>
                <span className="mt-4 inline-block rounded-full border border-line bg-paper px-2.5 py-1 text-[9.5px] font-bold uppercase tracking-[0.1em] text-faint">
                  {stage.tag}
                </span>
              </article>
            );
          })}
        </div>
      </section>

      <section className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="panel p-5">
          <div className="flex items-center gap-2">
            <ShieldCheck size={16} className="text-olive" />
            <h2 className="text-[13px] font-extrabold">Honest by construction</h2>
          </div>
          <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
            {[
              "Fibre composition is explicitly out of scope.",
              "No GSM, EPI, PPI, or yarn count is inferred from pixels.",
              "Confidence is an ordinal band, not a probability.",
              "No machine model, chemical recipe, or temperature is invented.",
              "Prompted classification is never described as fine-tuning.",
              "Every engineering recommendation carries a rule ID.",
            ].map((item) => (
              <div key={item} className="flex items-start gap-2 text-[11.5px] leading-relaxed text-muted">
                <span className="mt-1.5 h-1 w-1 shrink-0 rounded-full bg-lilac" />
                {item}
              </div>
            ))}
          </div>
        </div>
        <div className="panel flex flex-col justify-between p-5">
          <div>
            <div className="flex items-center gap-2">
              <CircleAlert size={15} className="text-wheat" />
              <h2 className="text-[13px] font-extrabold">Not a validation claim</h2>
            </div>
            <p className="mt-2 text-[11.5px] leading-relaxed text-muted">
              This is a working demonstration. Per-class benchmark results are only reported when the
              evaluation harness has actually been run, with the hosted-model configuration and date recorded.
            </p>
          </div>
          <Link to="/system" className="btn-secondary mt-4 w-fit !text-[11px]">
            See system status <ArrowRight size={13} />
          </Link>
        </div>
      </section>
    </div>
  );
}
