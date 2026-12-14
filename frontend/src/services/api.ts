import type {
  AnalysisCreateResponse,
  AnalysisRecord,
  AnalysisSummary,
  AppConfig,
  ProviderStatus,
  ReportResponse,
  SampleSummary,
  Stats,
  StatusResponse,
} from "../types/api";

const BASE = "/api";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function parseError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    const detail = data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          const loc = Array.isArray(item?.loc) ? item.loc.filter((x: unknown) => x !== "body").join(".") : "";
          return [loc, item?.msg].filter(Boolean).join(": ");
        })
        .join("; ");
    }
    if (detail && typeof detail === "object") return JSON.stringify(detail);
    return `Request failed (${response.status})`;
  } catch {
    return `Request failed (${response.status})`;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    throw new ApiError(await parseError(response), response.status);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const api = {
  getConfig: () => request<AppConfig>("/config"),
  getProviderStatus: () => request<ProviderStatus>("/provider/status"),
  getStats: () => request<Stats>("/stats"),
  listAnalyses: (limit = 50, offset = 0) =>
    request<AnalysisSummary[]>(`/analyses?limit=${limit}&offset=${offset}`),
  getAnalysis: (id: string) => request<AnalysisRecord>(`/analyses/${id}`),
  getStatus: (id: string) => request<StatusResponse>(`/analyses/${id}/status`),
  createAnalysis: (form: FormData) =>
    request<AnalysisCreateResponse>("/analyses", { method: "POST", body: form }),
  runAnalysis: (id: string) => request<{ status: string }>(`/analyses/${id}/run`, { method: "POST" }),
  retryAnalysis: (id: string) => request<{ status: string }>(`/analyses/${id}/retry`, { method: "POST" }),
  deleteAnalysis: (id: string) => request<void>(`/analyses/${id}`, { method: "DELETE" }),
  getReport: (id: string) => request<ReportResponse>(`/analyses/${id}/report`),
  listSamples: () => request<SampleSummary[]>("/samples"),
  analyseSample: (id: string) =>
    request<AnalysisCreateResponse>(`/samples/${id}/analyse`, { method: "POST" }),
  imageUrl: (analysisId: string, imageId: string, thumbnail = false) =>
    `${BASE}/analyses/${analysisId}/images/${imageId}${thumbnail ? "?thumbnail=true" : ""}`,
  pdfUrl: (id: string) => `${BASE}/analyses/${id}/report.pdf`,
  jsonUrl: (id: string) => `${BASE}/analyses/${id}/report.json`,
};

export function formatError(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "An unexpected error occurred.";
}
