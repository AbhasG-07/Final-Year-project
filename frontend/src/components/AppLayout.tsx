import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  ChevronRight,
  CircleAlert,
  Cpu,
  History,
  LayoutDashboard,
  Menu,
  Plus,
  ScanLine,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { Logo } from "./Logo";
import { useApp } from "../services/AppContext";
import { classNames } from "../lib/format";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/analyses/new", label: "New analysis", icon: Plus },
  { to: "/history", label: "History", icon: History },
  { to: "/system", label: "System", icon: SlidersHorizontal },
];

function SidebarContent({ onNavigate }: { onNavigate?: () => void }) {
  const { provider } = useApp();
  const location = useLocation();
  return (
    <div className="flex h-full flex-col">
      <div className="px-6 pb-8 pt-7">
        <Logo />
      </div>

      <nav className="flex-1 px-3">
        <div className="mb-2 px-3 text-[9.5px] font-bold uppercase tracking-[0.2em] text-faint">Workspace</div>
        <div className="space-y-1">
          {NAV.map((item) => {
            const Icon = item.icon;
            const active = item.end
              ? location.pathname === item.to
              : location.pathname === item.to || location.pathname.startsWith(`${item.to}/`);
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onNavigate}
                className={classNames(
                  "group flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] font-semibold no-underline transition",
                  active
                    ? "bg-lilac-soft text-lilac-deep"
                    : "text-muted hover:bg-paper hover:text-ink",
                )}
              >
                <span
                  className={classNames(
                    "grid h-7 w-7 place-items-center rounded-md border transition",
                    active
                      ? "border-lilac/25 bg-surface text-lilac-deep"
                      : "border-transparent text-faint group-hover:border-line group-hover:text-muted",
                  )}
                >
                  <Icon size={14.5} strokeWidth={2.1} />
                </span>
                {item.label}
                {active && <ChevronRight size={13} className="ml-auto text-lilac" />}
              </NavLink>
            );
          })}
        </div>

        <div className="mt-8 mb-2 px-3 text-[9.5px] font-bold uppercase tracking-[0.2em] text-faint">Pipeline</div>
        <div className="space-y-2 px-3">
          {[
            ["01", "Visual classification", "Hosted multimodal model"],
            ["02", "Engineering rules", "Deterministic · traceable"],
            ["03", "Specification report", "PDF · JSON · evidence"],
          ].map(([number, title, subtitle]) => (
            <div key={number} className="flex gap-2.5 py-1">
              <span className="mt-0.5 font-display text-[12px] font-semibold text-lilac">{number}</span>
              <span>
                <span className="block text-[11.5px] font-semibold leading-tight text-graphite">{title}</span>
                <span className="mt-0.5 block text-[10px] leading-tight text-faint">{subtitle}</span>
              </span>
            </div>
          ))}
        </div>
      </nav>

      <div className="mx-3 mb-3 rounded-xl border border-line bg-paper/70 p-3.5">
        <div className="flex items-center gap-2">
          <Cpu size={13} className="text-lilac-deep" />
          <span className="text-[9.5px] font-bold uppercase tracking-[0.17em] text-faint">Inference</span>
          <span
            className={classNames(
              "ml-auto h-1.5 w-1.5 rounded-full",
              provider?.configured ? (provider.fixture_mode ? "bg-wheat" : "bg-olive") : "bg-rust",
            )}
          />
        </div>
        <div className="mt-2 truncate text-[11.5px] font-bold text-graphite">
          {provider?.fixture_mode ? "Fixture mode" : provider?.configured ? "Hosted inference" : "Not configured"}
        </div>
        <div className="mt-0.5 truncate text-[10px] text-faint">
          {provider?.configured
            ? provider.fixture_mode
              ? "Labelled demonstration"
              : "Provider configured"
            : "Key not configured"}
        </div>
        <Link
          to="/system"
          onClick={onNavigate}
          className="mt-2.5 inline-flex items-center gap-1 text-[10.5px] font-bold text-lilac-deep no-underline hover:underline"
        >
          View system status <ChevronRight size={11} />
        </Link>
      </div>

      <div className="border-t border-line px-6 py-4">
        <p className="text-[9.5px] leading-relaxed text-faint">
          Decision support only. Fibre composition is out of scope. No fine-tuning is claimed.
        </p>
      </div>
    </div>
  );
}

export function AppLayout() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const { provider, config } = useApp();

  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
  }, [location.pathname]);

  return (
    <div className="min-h-screen lg:pl-[250px]">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-[250px] border-r border-line bg-surface/85 backdrop-blur lg:block">
        <SidebarContent />
      </aside>

      <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-line bg-paper/90 px-5 backdrop-blur lg:hidden">
        <Logo />
        <button
          type="button"
          className="grid h-9 w-9 place-items-center rounded-lg border border-line bg-surface text-ink"
          onClick={() => setOpen(true)}
          aria-label="Open navigation"
        >
          <Menu size={17} />
        </button>
      </header>

      {open && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-ink/30 backdrop-blur-sm" onClick={() => setOpen(false)} />
          <div className="absolute inset-y-0 left-0 w-[290px] border-r border-line bg-surface shadow-lift">
            <button
              type="button"
              className="absolute right-3 top-3 grid h-8 w-8 place-items-center rounded-lg border border-line text-muted"
              onClick={() => setOpen(false)}
              aria-label="Close navigation"
            >
              <X size={15} />
            </button>
            <SidebarContent onNavigate={() => setOpen(false)} />
          </div>
        </div>
      )}

      <main className="min-h-screen pb-20">
        {!provider?.configured && config && !config.fixtureMode && (
          <div className="border-b border-wheat/60 bg-[#FBF4E8]">
            <div className="shell flex flex-wrap items-center gap-2 py-2.5 text-[12px] text-[#6b5630]">
              <CircleAlert size={14} className="shrink-0" />
              <span className="font-semibold">Inference is not configured.</span>
              <span className="text-[#7d6a45]">
                The app will not fabricate predictions. Add a hosted inference provider key to the backend environment.
              </span>
              <Link to="/system" className="ml-auto font-bold text-[#6b5630]">
                Setup <span aria-hidden="true">→</span>
              </Link>
            </div>
          </div>
        )}
        {config?.fixtureMode && (
          <div className="border-b border-wheat/60 bg-[#FBF4E8]">
            <div className="shell flex flex-wrap items-center gap-2 py-2.5 text-[12px] text-[#6b5630]">
              <ShieldCheck size={14} className="shrink-0" />
              <span className="font-semibold">Fixture mode is active.</span>
              <span className="text-[#7d6a45]">
                Results are clearly labelled demonstrations; no model inference is being performed.
              </span>
            </div>
          </div>
        )}
        <Outlet />
      </main>
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  back,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  actions?: React.ReactNode;
  back?: { to: string; label: string };
}) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        {back && (
          <Link
            to={back.to}
            className="mb-2 inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-[0.12em] text-lilac-deep no-underline hover:underline"
          >
            ← {back.label}
          </Link>
        )}
        {eyebrow && <div className="eyebrow mb-2">{eyebrow}</div>}
        <h1 className="display text-[30px] leading-[1.08] sm:text-[36px]">{title}</h1>
        {description && <p className="mt-2 max-w-2xl text-[13px] leading-relaxed text-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function ScanIcon() {
  return <ScanLine size={14} />;
}
