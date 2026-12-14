import { NavLink, useParams } from "react-router-dom";
import { classNames } from "../lib/format";

const TABS = [
  { path: "classification", label: "Classification" },
  { path: "recommendations", label: "Recommendations" },
  { path: "report", label: "Report" },
  { path: "overview", label: "Evidence & inputs" },
];

export function AnalysisTabs({ reviewCount = 0 }: { reviewCount?: number }) {
  const { id } = useParams();
  return (
    <div className="no-scrollbar -mx-1 mb-6 flex gap-1 overflow-x-auto border-b border-line">
      {TABS.map((tab) => (
        <NavLink
          key={tab.path}
          to={`/analyses/${id}/${tab.path}`}
          className={({ isActive }) =>
            classNames(
              "relative shrink-0 px-3.5 py-3 text-[12px] font-bold no-underline transition",
              isActive ? "text-ink" : "text-muted hover:text-ink",
            )
          }
        >
          {({ isActive }) => (
            <>
              {tab.label}
              {tab.path === "classification" && reviewCount > 0 && (
                <span className="ml-1.5 rounded-full bg-rust-soft px-1.5 py-0.5 text-[9.5px] font-bold text-rust">
                  {reviewCount}
                </span>
              )}
              {isActive && <span className="absolute inset-x-2 -bottom-px h-[2px] rounded-full bg-lilac-deep" />}
            </>
          )}
        </NavLink>
      ))}
    </div>
  );
}
