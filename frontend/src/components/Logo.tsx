import { Link } from "react-router-dom";
import { classNames } from "../lib/format";

export function Logo({ compact = false, light = false }: { compact?: boolean; light?: boolean }) {
  return (
    <Link
      to="/"
      className={classNames(
        "group inline-flex items-center gap-2.5 no-underline",
        light ? "text-white" : "text-ink",
      )}
      aria-label="FabricSpec home"
    >
      <span
        className={classNames(
          "relative grid h-9 w-9 place-items-center overflow-hidden rounded-[9px] border",
          light ? "border-white/25 bg-white/10" : "border-ink/15 bg-ink",
        )}
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
          <path d="M4 7h16M4 12h16M4 17h16" stroke="#F7F3EB" strokeWidth="1.2" opacity="0.5" />
          <path d="M7 4v16M12 4v16M17 4v16" stroke="#C9B99A" strokeWidth="1.2" opacity="0.55" />
          <path d="M7 4c0 2 1.6 3 5 3s5-1 5-3M7 20c0-2 1.6-3 5-3s5 1 5 3" stroke="#EFEAF7" strokeWidth="1.3" fill="none" />
        </svg>
      </span>
      {!compact && (
        <span className="flex flex-col leading-none">
          <span className="text-[14.5px] font-extrabold tracking-[0.16em]">FABRICSPEC</span>
          <span
            className={classNames(
              "mt-1 text-[8.5px] font-semibold uppercase tracking-[0.2em]",
              light ? "text-white/55" : "text-faint",
            )}
          >
            Textile intelligence
          </span>
        </span>
      )}
    </Link>
  );
}
