import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  Image as ImageIcon,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  TriangleAlert,
} from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { AnalysisStatusChip } from "../components/StatusChips";
import { EmptyState, ErrorBanner, LoadingPanel } from "../components/ui";
import { api, formatError } from "../services/api";
import type { AnalysisStatus, AnalysisSummary } from "../types/api";
import { formatRelative, humanize } from "../lib/format";

const FILTERS: { value: "all" | AnalysisStatus; label: string }[] = [
  { value: "all", label: "All" },
  { value: "complete", label: "Complete" },
  { value: "running", label: "Running" },
  { value: "failed", label: "Failed" },
  { value: "draft", label: "Draft" },
];

export default function HistoryPage() {
  const [items, setItems] = useState<AnalysisSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<"all" | AnalysisStatus>("all");
  const [deleting, setDeleting] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setItems(await api.listAnalyses(100));
    } catch (err) {
      setError(formatError(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const filtered = useMemo(
    () =>
      items.filter((item) => {
        const matchesFilter = filter === "all" || item.status === filter;
        const haystack = `${item.title} ${item.garment_category ?? ""} ${item.structure ?? ""} ${item.weave ?? ""}`.toLowerCase();
        return matchesFilter && haystack.includes(query.toLowerCase());
      }),
    [items, filter, query],
  );

  const remove = async (item: AnalysisSummary) => {
    if (!window.confirm(`Delete “${item.title}” and its images?`)) return;
    setDeleting(item.id);
    try {
      await api.deleteAnalysis(item.id);
      setItems((current) => current.filter((entry) => entry.id !== item.id));
    } catch (err) {
      setError(formatError(err));
    } finally {
      setDeleting(null);
    }
  };

  return (
    <div className="shell py-8 lg:py-10">
      <PageHeader
        eyebrow="Analysis history"
        title="Sample archive"
        description="Every analysis is stored locally with its images, stage status, rule traces, and report."
        actions={
          <>
            <button type="button" className="btn-secondary !text-[11.5px]" onClick={load} disabled={loading}>
              <RefreshCw size={13} className={loading ? "animate-spin" : ""} /> Refresh
            </button>
            <Link to="/analyses/new" className="btn-lilac !text-[11.5px]">
              <Plus size={14} /> New analysis
            </Link>
          </>
        }
      />

      {error && <div className="mb-5"><ErrorBanner message={error} onRetry={load} /></div>}

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <div className="relative min-w-[220px] flex-1">
          <Search size={14} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-faint" />
          <input
            className="input pl-9"
            placeholder="Search by sample, category, structure…"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <div className="flex flex-wrap gap-1 rounded-full border border-line bg-surface p-1">
          {FILTERS.map((entry) => (
            <button
              key={entry.value}
              type="button"
              onClick={() => setFilter(entry.value)}
              className={`rounded-full px-3 py-1.5 text-[10.5px] font-bold transition ${
                filter === entry.value ? "bg-ink text-paper" : "text-muted hover:bg-paper"
              }`}
            >
              {entry.label}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <LoadingPanel label="Loading archive…" />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<ImageIcon size={20} />}
          title={items.length ? "No analyses match this filter" : "The archive is empty"}
          description={
            items.length
              ? "Adjust the search or status filter."
              : "Create an analysis from garment photographs to populate the archive."
          }
          actionLabel={items.length ? undefined : "New analysis"}
          actionTo={items.length ? undefined : "/analyses/new"}
        />
      ) : (
        <div className="panel overflow-hidden">
          <div className="hidden grid-cols-[2fr_0.7fr_0.7fr_0.6fr_0.7fr_auto] gap-3 border-b border-line bg-paper/60 px-4 py-2.5 text-[9px] font-bold uppercase tracking-[0.13em] text-faint md:grid">
            <span>Sample</span>
            <span>Structure</span>
            <span>Weave / knit</span>
            <span>Images</span>
            <span>Status</span>
            <span />
          </div>
          {filtered.map((item) => (
            <div
              key={item.id}
              className="grid grid-cols-[auto_1fr_auto] items-center gap-3 border-b border-line/70 px-4 py-3 transition last:border-0 hover:bg-lilac-mist/40 md:grid-cols-[2fr_0.7fr_0.7fr_0.6fr_0.7fr_auto]"
            >
              <Link to={`/analyses/${item.id}/classification`} className="flex min-w-0 items-center gap-3 no-underline">
                {item.thumbnail_url ? (
                  <img src={item.thumbnail_url} alt="" className="h-11 w-14 rounded-lg border border-line object-cover" />
                ) : (
                  <span className="grid h-11 w-14 place-items-center rounded-lg border border-line bg-paper text-faint">
                    <ImageIcon size={16} />
                  </span>
                )}
                <span className="min-w-0">
                  <span className="block truncate text-[12px] font-bold text-ink">{item.title}</span>
                  <span className="mt-0.5 block text-[10px] text-faint">
                    {formatRelative(item.created_at)} · {humanize(item.garment_category)}
                  </span>
                  {item.review_flags > 0 && (
                    <span className="mt-1 inline-flex items-center gap-1 text-[9px] font-bold text-rust">
                      <TriangleAlert size={9} /> {item.review_flags} review flags
                    </span>
                  )}
                </span>
              </Link>
              <span className="hidden text-[11px] font-medium text-graphite md:block">{humanize(item.structure)}</span>
              <span className="hidden text-[11px] text-muted md:block">{humanize(item.weave)}</span>
              <span className="hidden text-[11px] text-muted md:block">{item.image_count}</span>
              <span className="hidden md:block"><AnalysisStatusChip status={item.status} /></span>
              <span className="flex items-center gap-1">
                <Link
                  to={`/analyses/${item.id}/classification`}
                  className="grid h-8 w-8 place-items-center rounded-lg text-faint transition hover:bg-lilac-mist hover:text-lilac-deep"
                  aria-label={`Open ${item.title}`}
                >
                  <ArrowRight size={14} />
                </Link>
                <button
                  type="button"
                  className="grid h-8 w-8 place-items-center rounded-lg text-faint transition hover:bg-rust-soft hover:text-rust"
                  onClick={() => remove(item)}
                  disabled={deleting === item.id}
                  aria-label={`Delete ${item.title}`}
                >
                  <Trash2 size={13} className={deleting === item.id ? "animate-pulse" : ""} />
                </button>
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
