import { Link } from "react-router-dom";
import {
  Download,
  FileJson,
  FileText,
  Info,
  Printer,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
} from "lucide-react";
import { useAnalysisContext } from "./AnalysisDetail";
import { EmptyState, InfoNote } from "../components/ui";
import { api } from "../services/api";
import { formatDate, humanize, sanitizeModelText } from "../lib/format";

export default function ReportPage() {
  const { record } = useAnalysisContext();
  const report = record.report;

  if (!report) {
    return (
      <EmptyState
        icon={<FileText size={20} />}
        title="The report has not been generated"
        description="The deterministic rules or the report stage must complete before a specification can be downloaded."
        actionLabel="Open progress"
        actionTo={`/analyses/${record.id}/run`}
      />
    );
  }

  return (
    <div className="fade-in grid gap-5 lg:grid-cols-[225px_1fr]">
      <aside className="no-print">
        <div className="sticky top-6 space-y-3">
          <div className="panel p-4">
            <div className="eyebrow">Specification</div>
            <p className="mt-1 text-[11px] leading-relaxed text-muted">
              Report v{report.report_version} · {report.sections.length} sections · {report.rule_ids.length} rules
            </p>
            <div className="mt-3 flex flex-col gap-2">
              <a href={api.pdfUrl(record.id)} className="btn-primary !justify-start !text-[11px]" download>
                <Download size={13} /> Download PDF
              </a>
              <a href={api.jsonUrl(record.id)} className="btn-secondary !justify-start !text-[11px]" download>
                <FileJson size={13} /> Structured JSON
              </a>
              <button type="button" className="btn-ghost !justify-start !text-[11px]" onClick={() => window.print()}>
                <Printer size={13} /> Print
              </button>
            </div>
          </div>

          <nav className="panel max-h-[58vh] overflow-auto p-3">
            <div className="px-1 pb-1.5 text-[9px] font-bold uppercase tracking-[0.16em] text-faint">Contents</div>
            <ol className="space-y-0.5">
              {report.sections.map((section, index) => (
                <li key={section.id}>
                  <a
                    href={`#report-${section.id}`}
                    className="flex gap-2 rounded-md px-2 py-1.5 text-[10.5px] leading-snug text-muted no-underline transition hover:bg-lilac-mist hover:text-ink"
                  >
                    <span className="font-mono text-[9px] font-bold text-lilac">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <span>{sanitizeModelText(section.title.replace(/^\d+\.\s*/, ""))}</span>
                  </a>
                </li>
              ))}
            </ol>
          </nav>

          <div className="panel p-4">
            <div className="flex items-center gap-2">
              <Sparkles size={13} className="text-lilac-deep" />
              <p className="text-[10px] font-bold uppercase tracking-[0.1em] text-faint">Narrative source</p>
            </div>
            <p className="mt-1.5 text-[10.5px] leading-relaxed text-muted">
              {report.narrative_source.startsWith("llm")
                ? "Executive summary polished by a language model from a closed fact sheet."
                : "Executive summary generated deterministically. No language model rewrote it."}
            </p>
          </div>
        </div>
      </aside>

      <article className="panel overflow-hidden">
        <header className="relative border-b border-line bg-paper/50 px-6 py-6 sm:px-8">
          <div className="textile-grid pointer-events-none absolute right-0 top-0 h-full w-40 opacity-50" />
          <div className="relative">
            <div className="flex flex-wrap items-center gap-2">
              <span className="chip-lilac">Draft for expert review</span>
              <span className="chip-neutral">Report {report.report_version}</span>
              {report.is_fixture && <span className="chip-warn">Fixture</span>}
            </div>
            <h1 className="display mt-3 max-w-[30ch] text-[30px] leading-[1.05] sm:text-[36px]">
              {sanitizeModelText(report.title)}
            </h1>
            <p className="mt-2 text-[11.5px] text-muted">
              Generated {formatDate(report.generated_at)} · {report.is_fixture ? "Demonstration fixture" : "Hosted inference"}
            </p>
            <div className="mt-4 flex flex-wrap gap-2 text-[10px]">
              <span className="rounded-full border border-line bg-surface px-2.5 py-1 font-semibold text-muted">
                {report.rule_ids.length} rule traces
              </span>
              <span className="rounded-full border border-line bg-surface px-2.5 py-1 font-semibold text-muted">
                {report.review_flags.length} review flags
              </span>
              <span className="rounded-full border border-line bg-surface px-2.5 py-1 font-semibold text-muted">
                Fibre identification: not in scope
              </span>
            </div>
          </div>
        </header>

        <div className="space-y-8 px-6 py-7 sm:px-8">
          {report.sections.map((section, index) => (
            <section key={section.id} id={`report-${section.id}`} className="scroll-mt-6">
              <div className="mb-3 flex items-baseline gap-3 border-b border-line pb-2">
                <span className="font-mono text-[10px] font-bold text-lilac">
                  {String(index + 1).padStart(2, "0")}
                </span>
                <h2 className="display text-[22px] leading-tight">
                  {sanitizeModelText(section.title.replace(/^\d+\.\s*/, ""))}
                </h2>
              </div>

              {section.id === "executive_summary" ? (
                <div className="rounded-xl border border-lilac/15 bg-lilac-mist px-5 py-4">
                  <p className="text-[13px] leading-7 text-graphite">
                    {sanitizeModelText(section.body[0] ?? report.executive_summary)}
                  </p>
                </div>
              ) : (
                section.body.map((paragraph, paragraphIndex) => (
                  <p key={paragraphIndex} className="mb-3 text-[12.5px] leading-7 text-graphite">
                    {sanitizeModelText(paragraph)}
                  </p>
                ))
              )}

              {section.bullets.length > 0 && (
                <ul className="my-3 space-y-1.5">
                  {section.bullets.map((item, bulletIndex) => (
                    <li key={bulletIndex} className="flex items-start gap-2 text-[11.5px] leading-relaxed text-muted">
                      <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-lilac" />
                      {sanitizeModelText(item)}
                    </li>
                  ))}
                </ul>
              )}

              {section.tables.map((table, tableIndex) => (
                <div key={tableIndex} className="my-4">
                  {table.title && (
                    <div className="mb-1.5 text-[9.5px] font-bold uppercase tracking-[0.13em] text-lilac-deep">
                      {sanitizeModelText(table.title)}
                    </div>
                  )}
                  <div className="overflow-x-auto rounded-xl border border-line">
                    <table className="w-full min-w-[560px] border-collapse text-left">
                      <thead>
                        <tr className="bg-paper">
                          {table.columns.map((column) => (
                            <th
                              key={column}
                              className="border-b border-line px-3 py-2 text-[9px] font-bold uppercase tracking-[0.1em] text-faint"
                            >
                              {sanitizeModelText(column)}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {table.rows.map((row, rowIndex) => (
                          <tr key={rowIndex} className="border-b border-line/70 last:border-0 odd:bg-surface even:bg-paper/30">
                            {row.map((cell, cellIndex) => (
                              <td key={cellIndex} className="px-3 py-2 align-top text-[10.5px] leading-relaxed text-graphite">
                                {sanitizeModelText(cell)}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}

              {section.rule_refs.length > 0 && (
                <p className="text-[9px] leading-relaxed text-faint">
                  Rule trace: {sanitizeModelText(section.rule_refs.join(" · "))}
                </p>
              )}
            </section>
          ))}

          <div className="border-t border-line pt-5">
            <div className="flex items-start gap-2 rounded-xl border border-wheat/50 bg-[#FBF5E9] px-4 py-3">
              <Info size={14} className="mt-0.5 shrink-0 text-wheat" />
              <div>
                <p className="text-[11px] font-bold text-[#6b5630]">Decision support, not a released specification</p>
                <p className="mt-1 text-[10.5px] leading-relaxed text-[#7d6a45]">{sanitizeModelText(report.disclaimer)}</p>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-4 text-[9.5px] text-faint">
              <span className="inline-flex items-center gap-1">
                <ShieldCheck size={11} /> Rule engine v{record.rules?.engine_version ?? "—"}
              </span>
              <span>Schema {sanitizeModelText(String((report.model as Record<string, unknown>).schema_version ?? "—"))}</span>
              <span>Prompt {sanitizeModelText(String((report.model as Record<string, unknown>).prompt_version ?? "—"))}</span>
              <span>{humanize(report.status)}</span>
            </div>
          </div>
        </div>
      </article>
    </div>
  );
}
