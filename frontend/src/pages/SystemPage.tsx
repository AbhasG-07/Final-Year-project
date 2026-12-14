import { useState } from "react";
import { Link } from "react-router-dom";
import {
  BookOpen,
  Check,
  CircleAlert,
  Cloud,
  Code2,
  Copy,
  Cpu,
  Database,
  Download,
  ExternalLink,
  Eye,
  FlaskConical,
  Image as ImageIcon,
  KeyRound,
  QrCode,
  Layers,
  ScanLine,
  ShieldCheck,
  Smartphone,
  Terminal,
  X,
} from "lucide-react";
import { PageHeader } from "../components/AppLayout";
import { InfoNote, SectionTitle } from "../components/ui";
import { useApp } from "../services/AppContext";
import { formatDate, humanize } from "../lib/format";

const CANDIDATES = [
  {
    id: "gemini-4-argon",
    name: "Gemini 4 Argon",
    input: "text + image + PDF",
    context: "1.05M",
    price: "$4 / $20",
    allowance: "$15",
    selected: true,
    note: "Flagship multimodal reasoning; strongest photographic detail in the live probe.",
  },
  {
    id: "kimi-k3.1-pro",
    name: "Kimi K3.1 Pro",
    input: "text + image",
    context: "1.05M",
    price: "$2 / $10",
    allowance: "$60",
    selected: false,
    note: "Strong open-weight alternative; more Go headroom, higher output-token price.",
  },
  {
    id: "claude-haiku-5-5",
    name: "Claude Haiku 5.5",
    input: "text + image + PDF",
    context: "1.0M",
    price: "$0.10 / $0.50",
    allowance: "$15",
    selected: false,
    note: "Very low cost; concise evidence in the probe; less detailed on fine weave repeats.",
  },
  {
    id: "qwen3.8-max",
    name: "Qwen3.8 Max",
    input: "text + image",
    context: "1.0M",
    price: "$2 / $6",
    allowance: "$15",
    selected: false,
    note: "Zero-data-retention option; strong structured output; not yet benchmarked.",
  },
  {
    id: "gpt-6-luna",
    name: "GPT-6 Luna",
    input: "text + image",
    context: "1.05M",
    price: "$0.10 / $0.50",
    allowance: "$15",
    selected: false,
    note: "Cheap and fast; short evidence text in the probe; kept as a fallback.",
  },
  {
    id: "glm-5.4",
    name: "GLM-5.4",
    input: "text + image + PDF",
    context: "1.0M",
    price: "$1.40 / $4.40",
    allowance: "$15",
    selected: false,
    note: "Image-capable, no-retention option; not yet benchmarked on textile imagery.",
  },
];

function StatusRow({ label, value, ok = true }: { label: string; value: React.ReactNode; ok?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-3 border-b border-line/70 py-2 last:border-0">
      <span className="text-[10px] font-bold uppercase tracking-[0.1em] text-faint">{label}</span>
      <span className={`text-right text-[10.5px] font-semibold ${ok ? "text-graphite" : "text-rust"}`}>{value}</span>
    </div>
  );
}

export default function SystemPage() {
  const { config, provider, loading, refresh } = useApp();
  const [showKey, setShowKey] = useState(false);
  const [shareUrl, setShareUrl] = useState(() => window.location.origin);
  const [copied, setCopied] = useState(false);

  return (
    <div className="shell py-8 lg:py-10">
      <PageHeader
        eyebrow="System & transparency"
        title="What is running, and what it refuses to do"
        description="Provider configuration, model-selection evidence, dataset provenance, and the explicit limits of the demonstration."
        actions={
          <button type="button" className="btn-secondary !text-[11.5px]" onClick={() => void refresh()} disabled={loading}>
            Recheck provider
          </button>
        }
      />

      <div className="mb-5 grid gap-4 lg:grid-cols-[1.15fr_0.85fr]">
        <section className="panel p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="eyebrow">Inference provider</div>
              <h2 className="display mt-1.5 text-[23px]">
                {provider?.fixture_mode ? "Fixture mode" : provider?.configured ? "Live hosted inference" : "Not configured"}
              </h2>
            </div>
            <span className={provider?.configured && !provider.fixture_mode ? "chip-ok" : "chip-warn"}>
              {provider?.configured ? (provider.fixture_mode ? "demo" : "ready") : "offline"}
            </span>
          </div>
          <p className="mt-2 text-[11.5px] leading-relaxed text-muted">{provider?.message}</p>
          <div className="mt-3">
            <StatusRow label="Provider" value={config?.provider ?? "—"} />
            <StatusRow label="Model" value={config?.model ?? "—"} />
            <StatusRow label="API key" value={config?.providerConfigured ? "present in backend env" : "missing"} ok={Boolean(config?.providerConfigured)} />
            <StatusRow label="Schema" value={config?.schemaVersion ?? "—"} />
            <StatusRow label="Rule engine" value={`v${config?.engineVersion ?? "—"} · ${config?.ruleCount ?? 0} declared rules`} />
            <StatusRow label="Fine-tuning" value="Not implemented" />
            <StatusRow label="Fibre ID" value="Deferred / out of scope" />
          </div>
          {config && !config.providerConfigured && (
            <div className="mt-3">
              <InfoNote tone="warm">
                Add <code className="font-mono">FABRICSPEC_OPENCODE_API_KEY</code> to <code className="font-mono">.env</code>{" "}
                and restart the backend. The UI never receives or stores the key.
              </InfoNote>
            </div>
          )}
          <div className="mt-4 flex items-center gap-2">
            <button type="button" className="btn-ghost !text-[11px]" onClick={() => setShowKey((value) => !value)}>
              <KeyRound size={13} /> {showKey ? "Hide" : "Show"} environment template
            </button>
            <a href="/docs" target="_blank" rel="noreferrer" className="btn-ghost !text-[11px]">
              <Code2 size={13} /> API docs <ExternalLink size={11} />
            </a>
          </div>
          {showKey && (
            <pre className="mt-3 overflow-x-auto rounded-xl border border-line bg-ink p-4 text-[10.5px] leading-relaxed text-paper/90">
{`# repository .env
FABRICSPEC_PROVIDER=opencode-go
FABRICSPEC_MODEL=gemini-4-argon
FABRICSPEC_OPENCODE_API_KEY=oc_sk_...
FABRICSPEC_REPORT_LLM_ENABLED=true`}
            </pre>
          )}
        </section>

        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <Cloud size={15} className="text-lilac-deep" />
            <h2 className="text-[13px] font-extrabold">Go endpoint caveat</h2>
          </div>
          <p className="mt-2 text-[11.5px] leading-relaxed text-muted">
            OpenCode Go is documented for coding agents and requires a stable{" "}
            <code className="rounded bg-paper px-1 py-0.5 font-mono text-[10px]">x-opencode-session</code> header.
            FabricSpec sends a truthful client user agent and a per-analysis session ID. This integration works,
            but Go's terms target coding-agent traffic.
          </p>
          <div className="mt-3 rounded-lg border border-line bg-paper/60 px-3 py-2.5">
            <p className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-faint">Recommended for production</p>
            <p className="mt-1 text-[10.5px] leading-relaxed text-muted">
              OpenCode Console (pay-as-you-go) or any OpenAI-compatible vision endpoint. Provider selection is
              environment-driven and does not require frontend changes.
            </p>
          </div>
          <div className="mt-3 space-y-1.5">
            {[
              ["Key stored", "Backend env only"],
              ["Browser exposure", "None"],
              ["Session routing", "One ID per analysis"],
              ["Console balance", "Not used by Go mode"],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between text-[10.5px]">
                <span className="text-faint">{label}</span>
                <span className="font-semibold text-graphite">{value}</span>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="panel mb-5 overflow-hidden">
        <div className="grid gap-0 lg:grid-cols-[1.15fr_0.85fr]">
          <div className="p-5">
            <div className="flex items-center gap-2">
              <Smartphone size={15} className="text-lilac-deep" />
              <h2 className="text-[13px] font-extrabold">Open on a phone / judge QR</h2>
            </div>
            <p className="mt-2 text-[11.5px] leading-relaxed text-muted">
              Put this QR on your slide. On a hosted deployment it opens the live app on a phone;
              uploads and reports work in the mobile browser. Use the public HTTPS URL, not
              <code className="mx-1 rounded bg-paper px-1 font-mono text-[10px]">localhost</code>.
            </p>
            <label className="label mt-4" htmlFor="share-url">Public URL</label>
            <input
              id="share-url"
              className="input"
              value={shareUrl}
              onChange={(event) => {
                setShareUrl(event.target.value);
                setCopied(false);
              }}
              placeholder="https://your-deployment.example.com"
            />
            <div className="mt-2.5 flex flex-wrap gap-2">
              <button
                type="button"
                className="btn-secondary !text-[10.5px]"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(shareUrl);
                    setCopied(true);
                  } catch {
                    setCopied(false);
                  }
                }}
              >
                {copied ? <Check size={12} /> : <Copy size={12} />} {copied ? "Copied" : "Copy URL"}
              </button>
              <a
                href={`/api/qr?url=${encodeURIComponent(shareUrl)}`}
                download="fabricspec-qr.png"
                className="btn-secondary !text-[10.5px]"
              >
                <Download size={12} /> Download QR
              </a>
            </div>
            <p className="mt-2 text-[10px] leading-relaxed text-faint">
              Local demo alternative: run the backend on <code className="font-mono">0.0.0.0:8000</code>,
              find the laptop's LAN IP, and use <code className="font-mono">http://192.168.x.x:8000</code>.
              No camera API is used, so HTTP is sufficient for file uploads.
            </p>
          </div>
          <div className="flex flex-col items-center justify-center border-t border-line bg-paper/50 p-5 lg:border-l lg:border-t-0">
            <div className="relative rounded-2xl border border-line bg-surface p-3 shadow-card">
              <img
                src={`/api/qr?url=${encodeURIComponent(shareUrl)}`}
                alt="QR code for the FabricSpec deployment"
                className="h-40 w-40"
              />
              <span className="absolute -right-2 -top-2 grid h-8 w-8 place-items-center rounded-full bg-lilac-deep text-white">
                <QrCode size={15} />
              </span>
            </div>
            <p className="mt-3 max-w-[220px] text-center text-[10px] leading-relaxed text-faint">
              Scan to open FabricSpec. The QR is generated locally by the backend; the URL is not fetched.
            </p>
          </div>
        </div>
      </section>

      <section className="panel mb-5 overflow-hidden">
        <div className="border-b border-line px-5 py-4">
          <SectionTitle
            title="Model investigation and selection"
            description="Image-capable Go models inspected on 14 December 2026 from the live model catalogue. Prices are per 1M input / output tokens and can change."
          />
          <div className="flex flex-wrap gap-2">
            <span className="chip-ok"><Check size={10} /> selected: Gemini 4 Argon</span>
            <span className="chip-neutral">modalities verified</span>
            <span className="chip-warn">full benchmark pending</span>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead>
              <tr className="bg-paper/60">
                {["Model", "Inputs", "Context", "Price / 1M", "Go allowance", "Status", "Note"].map((heading) => (
                  <th key={heading} className="border-b border-line px-4 py-2 text-[9px] font-bold uppercase tracking-[0.1em] text-faint">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {CANDIDATES.map((model) => (
                <tr key={model.id} className={`border-b border-line/70 last:border-0 ${model.selected ? "bg-lilac-mist/70" : ""}`}>
                  <td className="px-4 py-2.5">
                    <div className="text-[11px] font-bold text-ink">{model.name}</div>
                    <div className="font-mono text-[9px] text-faint">{model.id}</div>
                  </td>
                  <td className="px-4 py-2.5 text-[10px] text-muted">{model.input}</td>
                  <td className="px-4 py-2.5 text-[10px] text-muted">{model.context}</td>
                  <td className="px-4 py-2.5 font-mono text-[10px] text-muted">{model.price}</td>
                  <td className="px-4 py-2.5 text-[10px] text-muted">{model.allowance}</td>
                  <td className="px-4 py-2.5">
                    {model.selected ? <span className="chip-ok !py-0.5">selected</span> : <span className="chip-neutral !py-0.5">candidate</span>}
                  </td>
                  <td className="max-w-[280px] px-4 py-2.5 text-[10px] leading-relaxed text-muted">{model.note}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="border-t border-line bg-paper/40 px-5 py-3 text-[10px] leading-relaxed text-faint">
          Selection prioritised photographic texture reasoning and structured output over context size. A live probe
          on a knitted texture produced a correct structure label with usable evidence. Per-class accuracy is not
          claimed until the evaluation script has been run with labelled samples; see{" "}
          <code className="font-mono">evaluation/README.md</code>.
        </div>
      </section>

      <div className="grid gap-4 lg:grid-cols-2">
        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <ShieldCheck size={15} className="text-olive" />
            <h2 className="text-[13px] font-extrabold">Scope and exclusions</h2>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            <div>
              <p className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-olive">Implemented</p>
              <ul className="mt-1.5 space-y-1.5">
                {[
                  "Woven vs knitted structure",
                  "Plain / twill / satin / dobby / jacquard",
                  "Knit subtype: jersey / rib / interlock / purl",
                  "Weight class, surface finish, stitch type",
                  "Machine, yarn, finishing, construction rules",
                  "PDF and JSON specification export",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-1.5 text-[10.5px] leading-relaxed text-muted">
                    <Check size={11} className="mt-0.5 shrink-0 text-olive" /> {item}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <p className="text-[9.5px] font-bold uppercase tracking-[0.12em] text-rust">Explicitly excluded</p>
              <ul className="mt-1.5 space-y-1.5">
                {[
                  "Fibre composition and blend ratio",
                  "NIR, cross-polarised, or microscopy sensing",
                  "GSM, EPI, PPI, yarn count from pixels",
                  "Chemical recipes, temperatures, concentrations",
                  "Exact machine models or vendor selection",
                  "Any claim of fine-tuning or benchmark accuracy",
                ].map((item) => (
                  <li key={item} className="flex items-start gap-1.5 text-[10.5px] leading-relaxed text-muted">
                    <X size={11} className="mt-0.5 shrink-0 text-rust" /> {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <section className="panel p-5">
          <div className="flex items-center gap-2">
            <Database size={15} className="text-lilac-deep" />
            <h2 className="text-[13px] font-extrabold">Dataset provenance</h2>
          </div>
          <p className="mt-2 text-[11px] leading-relaxed text-muted">
            The project dataset is public on Hugging Face. The demonstration uses no training, but the manifest
            vocabulary and reference imagery informed the taxonomy and the evaluation design.
          </p>
          <div className="mt-3 space-y-2">
            {[
              ["BDFD9 v3", "1,088 factory photographs · knit/woven · 9 defect classes · CC BY 4.0"],
              ["DTD subset", "240 texture close-ups · knitted/woven perceptual classes"],
              ["Batavia / Sarga", "4,303 manifest rows for plain/twill weaves · image files currently unavailable (404)"],
            ].map(([name, detail]) => (
              <div key={name} className="rounded-lg border border-line bg-paper/50 px-3 py-2">
                <p className="text-[10.5px] font-bold text-graphite">{name}</p>
                <p className="mt-0.5 text-[10px] leading-relaxed text-muted">{detail}</p>
              </div>
            ))}
          </div>
          <a
            href="https://huggingface.co/datasets/Ishuuuuuuu/Fabric-spec-dataset"
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-flex items-center gap-1 text-[10.5px] font-bold text-lilac-deep"
          >
            Open dataset <ExternalLink size={10} />
          </a>
          <div className="mt-3 flex items-start gap-2 rounded-lg border border-wheat/50 bg-[#FBF5E9] px-3 py-2 text-[10px] leading-relaxed text-[#6b5630]">
            <CircleAlert size={12} className="mt-0.5 shrink-0" />
            The Batavia/Sarga paths referenced by the manifest are not present in the repository. This is recorded
            as a dataset-integrity issue, not treated as available evidence.
          </div>
        </section>
      </div>

      <section className="panel mt-4 p-5">
        <SectionTitle
          title="Runtime and commands"
          description="This demonstration is a single-user local deployment. There is no authentication layer."
        />
        <div className="grid gap-4 md:grid-cols-3">
          {[
            [Terminal, "Backend", "cd backend\n.venv/bin/uvicorn app.main:app --reload --port 8000"],
            [Code2, "Frontend", "cd frontend\nnpm run dev"],
            [FlaskConical, "Tests", "cd backend\nPYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \\\n.venv/bin/pytest"],
          ].map(([Icon, title, code]) => {
            const Component = Icon as typeof Terminal;
            return (
              <div key={String(title)}>
                <div className="flex items-center gap-2">
                  <Component size={13} className="text-lilac-deep" />
                  <p className="text-[11px] font-bold">{String(title)}</p>
                </div>
                <pre className="mt-2 overflow-x-auto rounded-lg border border-line bg-ink px-3 py-2.5 text-[9.5px] leading-relaxed text-paper/90">
                  {String(code)}
                </pre>
              </div>
            );
          })}
        </div>
        <div className="mt-4 flex flex-wrap gap-3 text-[10px] text-faint">
          <span className="inline-flex items-center gap-1"><ScanLine size={11} /> API: /api/analyses</span>
          <span className="inline-flex items-center gap-1"><Eye size={11} /> OpenAPI: /docs</span>
          <span className="inline-flex items-center gap-1"><ImageIcon size={11} /> Uploads: JPEG / PNG / WebP</span>
          <span className="inline-flex items-center gap-1"><Layers size={11} /> SQLite + local file storage</span>
        </div>
      </section>
    </div>
  );
}
