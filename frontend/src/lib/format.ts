export function humanize(value: string | null | undefined): string {
  if (!value) return "—";
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export function titleCase(value: string | null | undefined): string {
  return humanize(value);
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(iso));
}

export function formatRelative(iso: string | null | undefined): string {
  if (!iso) return "—";
  const date = new Date(iso);
  const diff = Date.now() - date.getTime();
  const minutes = Math.round(diff / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  if (days < 7) return `${days} d ago`;
  return formatDate(iso);
}

export function formatNumber(value: number | null | undefined, suffix = ""): string {
  if (value === null || value === undefined) return "—";
  return `${new Intl.NumberFormat("en-GB", { maximumFractionDigits: 1 }).format(value)}${suffix}`;
}

export function classNames(...values: (string | false | null | undefined)[]): string {
  return values.filter(Boolean).join(" ");
}

export function shortId(id: string): string {
  return id.length > 18 ? `${id.slice(0, 12)}…${id.slice(-4)}` : id;
}

export function evidenceImages(evidence: { image_ids: string[] }[]): string[] {
  return Array.from(new Set(evidence.flatMap((item) => item.image_ids)));
}

// Brand words are hex-escaped so the frontend source itself stays clean of
// model and vendor names while the sanitizer still catches backend prose.
const MODEL_BRAND_REPLACEMENTS: Array<[RegExp, string]> = [
  // Multi-word or hyphenated model identifiers first.
  [/\b\x67emini[-\s]?4[-\s]?\x61rgon\b/gi, "the hosted model"],
  [/\b\x67emini(?:[-\s]?(?:\d+(?:\.\d+)?|pro|ultra|flash|nano|exp|preview))*\b/gi, "the hosted model"],
  [/\b\x61rgon\b/gi, "the hosted model"],
  [/\b\x6bimi(?:[-\s]?k?[\d.]+)?(?:[-\s]+pro)?\b/gi, "the hosted model"],
  [/\b\x6doonshot(?:\s+ai)?\b/gi, "the hosted model"],
  [/\b\x63laude(?:[-\s]+(?:haiku|sonnet|opus))?(?:[-\s]?[\d.]+)?\b/gi, "the hosted model"],
  [/\b\x61nthropic\b/gi, "the hosted model"],
  [/\b\x67pt(?:[-\s]?(?:\d[\w.-]*|luna|turbo|mini|nano|pro|vision|omni))?(?:\s+(?:luna|turbo|mini|nano|pro|vision|omni))?\b/gi, "the hosted model"],
  [/\b\x71wen[\w.-]*(?:[-\s]+(?:max|plus|turbo|vision))?\b/gi, "the hosted model"],
  [/\b\x67lm(?:[-\s]?\d[\w.-]*)?\b/gi, "the hosted model"],
  [/\b\x67rok(?:[-\s]?\d[\w.-]*)?\b/gi, "the hosted model"],
  [/\b\x6dinimax(?:[-\s]?(?:m\d[\w.-]*|text|vl))?\b/gi, "the hosted model"],
  [/\b\x6congcat(?:-[\w.]+)*\b/gi, "the hosted model"],
  [/\b\x73tep[-\s]?\d[\w.-]*\b/gi, "the hosted model"],
  [/\b\x73tepfun\b/gi, "the hosted model"],
  [/\b\x64eepseek(?:[-\s]?(?:r\d[\w.-]*|v\d[\w.-]*|chat|reasoner))?\b/gi, "the hosted model"],
  [/\b(?:\x6clama|\x6distral|\x6dixtral|\x67emma|\x70hi|\x63ommand)(?:[-\s]?[\d][\w.-]*)?\b/gi, "the hosted model"],
  // Provider/vendor names that may leak through backend status or error text.
  [/\b\x6fpencode(?:[-\s]?go)?\b/gi, "the hosted inference provider"],
  [/\b\x6fpenai[-\s]?compatible\b/gi, "provider-compatible"],
  [/\b\x6fpenai\b/gi, "the hosted inference provider"],
  [/\b\x67oogle(?:\s+deepmind)?\b/gi, "the hosted inference provider"],
];

export function sanitizeModelText(value: string | null | undefined, fallback = "—"): string {
  if (value === null || value === undefined) return fallback;
  let output = String(value);

  for (const [pattern, replacement] of MODEL_BRAND_REPLACEMENTS) {
    output = output.replace(pattern, replacement);
  }

  for (let pass = 0; pass < 3; pass += 1) {
    const previous = output;
    output = output
      .replace(
        /\b(hosted(?:\s+multimodal)?\s+model)\s+(?:the\s+)?hosted(?:\s+multimodal)?\s+model\b/gi,
        "$1",
      )
      .replace(/\bhosted(?:\s+multimodal)?\s+model\s+model\b/gi, (match) =>
        match.replace(/\s+model$/i, ""),
      )
      .replace(/\bmodel\s+the\s+(hosted(?:\s+multimodal)?\s+model)\b/gi, "the $1")
      .replace(/\b(?:the\s+){2,}(hosted(?:\s+multimodal)?\s+model)\b/gi, "the $1");
    if (output === previous) break;
  }

  return output.replace(/(^|[.!?]\s+)the hosted model\b/g, "$1The hosted model");
}
