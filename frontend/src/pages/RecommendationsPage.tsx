import { Link } from "react-router-dom";
import {
  ArrowRight,
  Boxes,
  CircleAlert,
  Cpu,
  Factory,
  FileText,
  GitBranch,
  Info,
  Layers,
  ListChecks,
  Scissors,
  Shirt,
  Workflow,
} from "lucide-react";
import { useAnalysisContext } from "./AnalysisDetail";
import { EmptyState, InfoNote, SectionTitle } from "../components/ui";
import { RuleTraceCard } from "../components/RuleTraceCard";
import { humanize } from "../lib/format";
import type { ModuleResult, ProcessStep, RuleEngineResult } from "../types/api";

const MODULE_META: Record<
  string,
  { icon: typeof Boxes; index: string; description: string }
> = {
  loom_selection: {
    icon: Factory,
    index: "01",
    description: "Machine class from weave/knit structure, width, and production volume. Never an exact vendor model.",
  },
  yarn_preparation: {
    icon: GitBranch,
    index: "02",
    description: "The paper's short-staple reference chain, with combing and spinning route left conditional on fibre.",
  },
  finishing: {
    icon: Workflow,
    index: "03",
    description: "Ordered wet and mechanical finishing. Mercerisation and heat-setting are guarded by fibre chemistry.",
  },
  garment_construction: {
    icon: Scissors,
    index: "04",
    description: "ISO 4915 stitch and ISO 4916 seam guidance, thread/needle starting points, and an assembly sequence.",
  },
};

function statusChip(status: ModuleResult["status"]) {
  if (status === "ok") return <span className="chip-ok">resolved</span>;
  if (status === "conditional") return <span className="chip-lilac">conditional</span>;
  return <span className="chip-warn">insufficient input</span>;
}

function applicabilityChip(applicability: ProcessStep["applicability"]) {
  const map: Record<ProcessStep["applicability"], string> = {
    core: "chip-ok",
    conditional: "chip-lilac",
    not_applicable: "chip-neutral",
    withheld: "chip-warn",
  };
  return <span className={map[applicability]}>{applicability.replace("_", " ")}</span>;
}

function ModuleSection({ module }: { module: ModuleResult }) {
  const meta = MODULE_META[module.module_id] ?? { icon: Boxes, index: "—", description: "" };
  const Icon = meta.icon;
  return (
    <section id={module.module_id} className="panel scroll-mt-24 overflow-hidden">
      <div className="border-b border-line bg-paper/40 px-5 py-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="flex gap-3">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-lilac/20 bg-lilac-soft text-lilac-deep">
              <Icon size={16} />
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-display text-[11px] font-semibold text-lilac">{meta.index}</span>
                <h2 className="display text-[19px] leading-tight">{module.module_name}</h2>
                {statusChip(module.status)}
              </div>
              <p className="mt-0.5 text-[10.5px] text-faint">
                rule module v{module.version} · {module.recommendations.length} rule{module.recommendations.length === 1 ? "" : "s"} fired
              </p>
            </div>
          </div>
          <span className="text-[10px] font-semibold text-faint">{meta.description}</span>
        </div>
        <p className="mt-3 text-[12px] leading-relaxed text-graphite">{module.summary}</p>
      </div>

      {module.module_id === "loom_selection" && module.primary_machine && (
        <div className="border-b border-line px-5 py-4">
          <div className="grid gap-3 sm:grid-cols-[1.2fr_0.8fr]">
            <div className="rounded-xl border border-lilac/20 bg-lilac-mist px-4 py-3.5">
              <div className="eyebrow !text-lilac-deep">Primary machine family</div>
              <p className="mt-1.5 font-display text-[21px] font-semibold leading-tight">{module.primary_machine.machine_class}</p>
              <p className="mt-1 text-[11px] leading-relaxed text-lilac-deep/80">{module.primary_machine.reason}</p>
            </div>
            <div className="rounded-xl border border-line bg-surface px-4 py-3.5">
              <div className="eyebrow">Alternatives / rejected routes</div>
              {module.machine_alternatives.length ? (
                <ul className="mt-1.5 space-y-1.5">
                  {module.machine_alternatives.map((alternative, index) => (
                    <li key={index} className="text-[11px] leading-relaxed text-muted">
                      <span className="font-bold text-graphite">{alternative.machine_class}</span>
                      <span className="ml-1 rounded-full bg-paper px-1.5 py-0.5 text-[8.5px] font-bold uppercase tracking-[0.06em] text-faint">
                        {alternative.fit}
                      </span>
                      <span className="mt-0.5 block">{alternative.reason}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-1.5 text-[11px] text-muted">No alternative was recommended.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {module.process_chain.length > 0 && (
        <div className="border-b border-line px-5 py-4">
          <div className="mb-3 flex items-center gap-2">
            <ListChecks size={14} className="text-lilac-deep" />
            <h3 className="text-[11.5px] font-extrabold">
              {module.module_id === "garment_construction" ? "Provisional assembly sequence" : "Process chain"}
            </h3>
          </div>
          <ol className="space-y-0">
            {module.process_chain.map((step, index) => (
              <li key={step.key} className="relative flex gap-3 pb-3.5 last:pb-0">
                {index < module.process_chain.length - 1 && (
                  <span className="absolute left-[11px] top-6 h-[calc(100%-10px)] w-px bg-line" />
                )}
                <span className="relative z-10 grid h-6 w-6 shrink-0 place-items-center rounded-full border border-line bg-surface font-mono text-[9.5px] font-bold text-muted">
                  {step.order}
                </span>
                <div className="min-w-0 flex-1 pt-0.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-[11.5px] font-bold text-ink">{step.name}</p>
                    {applicabilityChip(step.applicability)}
                    <span className="font-mono text-[9px] text-faint">{step.rule_id}</span>
                  </div>
                  {step.condition && (
                    <p className="mt-0.5 text-[10.5px] leading-relaxed text-lilac-deep">If: {step.condition}</p>
                  )}
                  <p className="mt-0.5 text-[10.5px] leading-relaxed text-muted">{step.rationale}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      <div className="px-5 py-3">
        <div className="mb-1 flex items-center gap-2 py-1">
          <Info size={13} className="text-lilac-deep" />
          <h3 className="text-[11.5px] font-extrabold">Traceable recommendations</h3>
          <span className="text-[10px] text-faint">Expand a rule to inspect inputs, assumptions, and source.</span>
        </div>
        <div>
          {module.recommendations.map((trace, index) => (
            <RuleTraceCard key={`${trace.rule_id}-${index}`} trace={trace} defaultOpen={index === 0 && module.recommendations.length <= 3} />
          ))}
        </div>
      </div>

      {module.missing_information.length > 0 && (
        <div className="border-t border-line bg-[#FBF5E9] px-5 py-3">
          <div className="flex items-start gap-2">
            <CircleAlert size={13} className="mt-0.5 shrink-0 text-wheat" />
            <div>
              <p className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-[#8a7649]">
                Missing information for this module
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[10.5px] leading-relaxed text-[#6b5630]">
                {module.missing_information.map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {module.notes.length > 0 && (
        <div className="border-t border-line px-5 py-3">
          <ul className="space-y-1">
            {module.notes.map((note, index) => (
              <li key={index} className="text-[10px] leading-relaxed text-faint">· {note}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

export default function RecommendationsPage() {
  const { record } = useAnalysisContext();
  const rules: RuleEngineResult | null = record.rules;

  if (!rules) {
    return (
      <EmptyState
        icon={<Cpu size={20} />}
        title="Rule engine output is not available"
        description="The deterministic stage has not completed. If the analysis failed, retry it from the header."
        actionLabel="Open progress"
        actionTo={`/analyses/${record.id}/run`}
      />
    );
  }

  const activeRuleCount = rules.modules.reduce((sum, module) => sum + module.recommendations.length, 0);
  const conditionalModules = rules.modules.filter((module) => module.status !== "ok").length;

  return (
    <div className="fade-in space-y-5">
      <div className="panel overflow-hidden">
        <div className="grid gap-0 lg:grid-cols-[1.25fr_0.75fr]">
          <div className="p-5">
            <div className="eyebrow">Deterministic authority</div>
            <h2 className="display mt-1.5 text-[25px] leading-tight">
              {rules.primary_machine?.machine_class ?? "Machine family unresolved"}
            </h2>
            <p className="mt-2 max-w-2xl text-[11.5px] leading-relaxed text-muted">
              The rule engine — not the language model — selects machinery and process steps. It is versioned,
              reproducible for the same inputs, and every recommendation carries an auditable rule ID.
            </p>
            <div className="mt-4 flex flex-wrap gap-2">
              <span className="chip-lilac">engine v{rules.engine_version}</span>
              <span className="chip-neutral">{activeRuleCount} rules fired</span>
              <span className="chip-neutral">{rules.modules.length} modules</span>
              <span className={conditionalModules ? "chip-warn" : "chip-ok"}>
                {conditionalModules} conditional module{conditionalModules === 1 ? "" : "s"}
              </span>
            </div>
          </div>
          <div className="border-t border-line bg-paper/50 p-5 lg:border-l lg:border-t-0">
            <div className="flex items-center gap-2">
              <Layers size={14} className="text-lilac-deep" />
              <h3 className="text-[11.5px] font-extrabold">Jump to a module</h3>
            </div>
            <div className="mt-2.5 space-y-1">
              {rules.modules.map((module) => (
                <a
                  key={module.module_id}
                  href={`#${module.module_id}`}
                  className="flex items-center justify-between rounded-lg px-2 py-1.5 text-[11px] text-muted no-underline transition hover:bg-surface hover:text-ink"
                >
                  <span>{module.module_name}</span>
                  <ArrowRight size={12} className="text-faint" />
                </a>
              ))}
            </div>
          </div>
        </div>
      </div>

      {rules.review_flags.length > 0 && (
        <div className="rounded-xl border border-rust/25 bg-rust-soft px-4 py-3">
          <div className="flex items-center gap-2">
            <Shirt size={14} className="text-rust" />
            <p className="text-[11px] font-bold text-rust">{rules.review_flags.length} engineering review flags</p>
          </div>
          <ul className="mt-1.5 flex flex-wrap gap-x-4 gap-y-1">
            {rules.review_flags.map((flag, index) => (
              <li key={index} className="text-[10.5px] leading-relaxed text-[#7a4326]">· {flag}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="space-y-5">
        {rules.modules.map((module) => (
          <ModuleSection key={module.module_id} module={module} />
        ))}
      </div>

      <section className="panel p-5">
        <SectionTitle
          title="Consolidated missing information"
          description="These items prevent the recommendations from becoming a released production specification."
        />
        <div className="grid gap-2 sm:grid-cols-2">
          {rules.overall_missing_information.map((item, index) => (
            <div key={index} className="flex items-start gap-2 rounded-lg border border-line bg-paper/60 px-3 py-2 text-[11px] leading-relaxed text-muted">
              <CircleAlert size={12} className="mt-0.5 shrink-0 text-wheat" />
              {item}
            </div>
          ))}
        </div>
      </section>

      <div className="panel flex flex-wrap items-center justify-between gap-3 bg-ink px-5 py-4">
        <div>
          <div className="text-[9.5px] font-bold uppercase tracking-[0.16em] text-white/45">Next stage</div>
          <p className="mt-1 text-[13px] font-bold text-white">Generate the fixed-template specification</p>
        </div>
        <Link to={`/analyses/${record.id}/report`} className="btn-lilac !text-[11.5px]">
          <FileText size={14} /> Open report
        </Link>
      </div>
    </div>
  );
}
