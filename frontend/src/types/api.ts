export type AnalysisStatus = "draft" | "running" | "complete" | "failed";
export type StageStatus = "pending" | "running" | "complete" | "failed" | "skipped";

export type ImageKind = "full_garment" | "macro_fabric" | "seam_detail";
export type ClassificationStatus = "observed" | "measured" | "inferred" | "unknown";
export type ConfidenceBand = "low" | "medium" | "high";

export interface ImageAsset {
  id: string;
  kind: ImageKind;
  filename: string;
  content_type: string;
  size_bytes: number;
  width: number;
  height: number;
  sha256: string;
  source_url: string | null;
  attribution: string | null;
  position: number;
}

export interface AnalysisMetadata {
  garment_category: string | null;
  intended_use: string | null;
  garment_weight_g: number | null;
  fabric_gsm: number | null;
  fabric_width_cm: number | null;
  production_volume_m: number | null;
  care_label_text: string | null;
  declared_material: string | null;
  notes: string | null;
}

export interface VisualEvidence {
  observation: string;
  image_ids: string[];
  image_kinds: ImageKind[];
}

export interface PropertyAssessment {
  property: string;
  value: string;
  status: ClassificationStatus;
  confidence_band: ConfidenceBand;
  evidence: VisualEvidence[];
  rationale: string;
  missing_information: string[];
  human_review_required: boolean;
}

export interface StitchAssessment extends PropertyAssessment {
  stitch_class: string;
  iso_reference: string;
  locations: string[];
}

export interface ImageSetAssessment {
  quality: "good" | "limited" | "poor" | "unknown";
  quality_notes: string[];
  macro_coverage: boolean;
  seam_coverage: boolean;
  full_garment_coverage: boolean;
  adequate_for_weave: boolean;
  adequate_for_stitch: boolean;
}

export interface ModelProvenance {
  provider: string;
  model_id: string;
  prompt_version: string;
  schema_version: string;
  evaluated_at: string;
  latency_ms: number | null;
  retries: number;
  usage: Record<string, unknown>;
  is_fixture: boolean;
  notes: string[];
}

export interface ClassificationResult {
  schema_version: string;
  analysis_id: string;
  provenance: ModelProvenance;
  structure: PropertyAssessment;
  weave: PropertyAssessment;
  knit: PropertyAssessment;
  weight: PropertyAssessment;
  surface_finishes: PropertyAssessment[];
  stitches: StitchAssessment[];
  construction_observations: string[];
  image_quality: ImageSetAssessment;
  overall_limitations: string[];
  review_flags: string[];
  measured_gsm: number | null;
  model_summary: string;
}

export interface StageState {
  key: "classification" | "rules" | "report";
  label: string;
  status: StageStatus;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  error: string | null;
  message: string | null;
}

export interface PipelineStages {
  classification: StageState;
  rules: StageState;
  report: StageState;
}

export interface RuleTrace {
  rule_id: string;
  title: string;
  recommendation: string;
  rationale: string;
  inputs_used: Record<string, unknown>;
  assumptions: string[];
  missing_information: string[];
  human_confirmation_required: boolean;
  source: string;
  category: "machine" | "process" | "construction" | "constraint" | "evidence";
}

export interface ProcessStep {
  order: number;
  key: string;
  name: string;
  applicability: "core" | "conditional" | "not_applicable" | "withheld";
  condition: string | null;
  rationale: string;
  rule_id: string;
}

export interface ModuleResult {
  module_id: string;
  module_name: string;
  version: string;
  status: "ok" | "conditional" | "insufficient_input";
  summary: string;
  recommendations: RuleTrace[];
  process_chain: ProcessStep[];
  missing_information: string[];
  assumptions: string[];
  notes: string[];
  human_review_required: boolean;
  primary_machine: Record<string, string> | null;
  machine_alternatives: Record<string, string>[];
}

export interface RuleEngineResult {
  analysis_id: string;
  engine_version: string;
  generated_at: string;
  inputs: Record<string, unknown>;
  modules: ModuleResult[];
  primary_machine: Record<string, string> | null;
  machine_alternatives: Record<string, string>[];
  overall_missing_information: string[];
  assumptions: string[];
  review_flags: string[];
  is_deterministic: boolean;
}

export interface ReportTable {
  title: string;
  columns: string[];
  rows: string[][];
}

export interface ReportSection {
  id: string;
  title: string;
  body: string[];
  bullets: string[];
  tables: ReportTable[];
  rule_refs: string[];
}

export interface ReportDocument {
  report_version: string;
  generated_at: string;
  analysis_id: string;
  title: string;
  status: string;
  executive_summary: string;
  narrative_source: string;
  model: Record<string, unknown>;
  sections: ReportSection[];
  rule_ids: string[];
  review_flags: string[];
  is_fixture: boolean;
  disclaimer: string;
}

export interface AnalysisRecord {
  id: string;
  created_at: string;
  updated_at: string;
  status: AnalysisStatus;
  title: string;
  metadata: AnalysisMetadata;
  images: ImageAsset[];
  stages: PipelineStages;
  classification: ClassificationResult | null;
  rules: RuleEngineResult | null;
  report: ReportDocument | null;
  error: string | null;
  failed_stage: string | null;
  is_fixture: boolean;
  model_id: string | null;
  provider: string | null;
}

export interface AnalysisSummary {
  id: string;
  created_at: string;
  updated_at: string;
  status: AnalysisStatus;
  title: string;
  structure: string | null;
  weave: string | null;
  weight: string | null;
  garment_category: string | null;
  image_count: number;
  review_flags: number;
  is_fixture: boolean;
  model_id: string | null;
  thumbnail_url: string | null;
}

export interface StatusResponse {
  id: string;
  status: AnalysisStatus;
  stages: PipelineStages;
  progress: number;
  error: string | null;
  failed_stage: string | null;
  is_fixture: boolean;
  model_id: string | null;
  review_flags: string[];
}

export interface AppConfig {
  appName: string;
  appVersion: string;
  schemaVersion: string;
  environment: string;
  provider: string;
  model: string;
  providerConfigured: boolean;
  fixtureMode: boolean;
  maxImagesPerAnalysis: number;
  maxImageBytes: number;
  reportLlmEnabled: boolean;
  reportLlmConfigured: boolean;
  taxonomy: Record<string, string[]>;
  imageKinds: { value: ImageKind; label: string }[];
  ruleCount: number;
  engineVersion: string;
  fibreIdentification: string;
  fineTuning: boolean;
}

export interface ProviderStatus {
  provider: string;
  model: string;
  configured: boolean;
  fixture_mode: boolean;
  message: string;
  checked_at: string;
}

export interface Stats {
  total: number;
  complete: number;
  failed: number;
  images: number;
}

export interface AnalysisCreateResponse {
  id: string;
  status: AnalysisStatus;
  title: string;
  images: ImageAsset[];
}

export interface SampleSummary {
  id: string;
  name: string;
  description: string;
  image_count: number;
  attribution: string[];
}

export interface ReportResponse {
  report: ReportDocument;
  classification: ClassificationResult | null;
  rules: RuleEngineResult | null;
}

export interface ApiErrorShape {
  detail?: string | { msg?: string; loc?: (string | number)[] }[] | Record<string, unknown>;
}
